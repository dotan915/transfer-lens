"""Persist Gemini request reservations and reusable assessments on this machine."""

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
import sqlite3
from typing import Literal
from zoneinfo import ZoneInfo


PACIFIC = ZoneInfo("America/Los_Angeles")
Workload = Literal["live", "eval"]


def next_reset(now: datetime) -> datetime:
    tomorrow = now.astimezone(PACIFIC).date() + timedelta(days=1)
    return datetime.combine(tomorrow, time.min, PACIFIC).astimezone(timezone.utc)


@dataclass(frozen=True)
class QuotaBlock:
    reason: Literal["daily_quota", "eval_reserve", "throttled", "provider_quota"]
    retry_at: datetime


class GeminiQuota:
    def __init__(self, path: Path, daily_limit: int, eval_reserve: int, min_interval: float):
        self.path = path
        self.daily_limit = daily_limit
        self.eval_reserve = eval_reserve
        self.min_interval = min_interval
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=5)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY, pacific_day TEXT NOT NULL, sent_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS attempts_day ON attempts(pacific_day);
                CREATE TABLE IF NOT EXISTS provider_block (
                    id INTEGER PRIMARY KEY CHECK (id = 1), blocked_until REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS assessment_cache (
                    cache_key TEXT PRIMARY KEY, assessment TEXT NOT NULL, expires_at REAL NOT NULL
                );
            """)

    def reserve(self, workload: Workload, now: datetime | None = None) -> QuotaBlock | None:
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = now or datetime.now(timezone.utc)
            day = now.astimezone(PACIFIC).date().isoformat()
            stamp = now.timestamp()
            blocked = db.execute("SELECT blocked_until FROM provider_block WHERE id = 1").fetchone()
            if blocked and blocked[0] > stamp:
                return QuotaBlock("provider_quota", datetime.fromtimestamp(blocked[0], timezone.utc))
            used = db.execute("SELECT COUNT(*) FROM attempts WHERE pacific_day = ?", (day,)).fetchone()[0]
            if used >= self.daily_limit:
                return QuotaBlock("daily_quota", next_reset(now))
            if workload == "eval" and used >= self.daily_limit - self.eval_reserve:
                return QuotaBlock("eval_reserve", next_reset(now))
            previous = db.execute("SELECT sent_at FROM attempts ORDER BY id DESC LIMIT 1").fetchone()
            if self.min_interval and previous and stamp < previous[0] + self.min_interval:
                return QuotaBlock("throttled", datetime.fromtimestamp(previous[0] + self.min_interval, timezone.utc))
            db.execute("INSERT INTO attempts (pacific_day, sent_at) VALUES (?, ?)", (day, stamp))
        return None

    def pause(self, until: datetime) -> None:
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("""
                INSERT INTO provider_block VALUES (1, ?)
                ON CONFLICT(id) DO UPDATE SET blocked_until = MAX(blocked_until, excluded.blocked_until)
            """, (until.timestamp(),))

    def cache_get(self, key: str) -> str | None:
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            row = db.execute(
                "SELECT assessment FROM assessment_cache WHERE cache_key = ? AND expires_at > ?",
                (key, datetime.now(timezone.utc).timestamp()),
            ).fetchone()
            return row[0] if row else None

    def cache_put(self, key: str, assessment: str) -> None:
        now = datetime.now(timezone.utc)
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("DELETE FROM assessment_cache WHERE expires_at <= ?", (now.timestamp(),))
            db.execute("""
                INSERT INTO assessment_cache VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET assessment = excluded.assessment, expires_at = excluded.expires_at
            """, (key, assessment, (now + timedelta(days=7)).timestamp()))
