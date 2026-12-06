import json
from pathlib import Path

from src.risk_engine.case_store import CaseStore

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_demo_watchlist_uses_only_synthetic_accounts():
    entries = json.loads((DATA_DIR / "watchlist.json").read_text(encoding="utf-8"))
    accounts = {entry["recipient_account"] for entry in entries}
    assert {"000000000001", "000000000002"} <= accounts
    assert all(
        entry["source"] == "DEMO_SEED"
        for entry in entries
        if entry["recipient_account"] in {"000000000001", "000000000002"}
    )


def test_cases_store_starts_empty_without_local_case_file(tmp_path):
    cases, _ = CaseStore(tmp_path).snapshot()
    assert cases == []
