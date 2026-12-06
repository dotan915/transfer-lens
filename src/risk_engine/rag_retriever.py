"""A local, hot-reloadable index of simulated fraud patterns."""

from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
from threading import RLock

from sklearn.feature_extraction.text import TfidfVectorizer

from .case_store import _write_list
from .pii_masker import mask_pii
from .schemas import ScamPattern


SEED_PATH = Path(__file__).resolve().parents[2] / "data/scam_patterns_kb.json"
MIN_SIMILARITY = 0.32
STRONG_SIMILARITY = 0.62


@dataclass(frozen=True)
class PatternMatch:
    pattern: ScamPattern
    similarity: float


@lru_cache(maxsize=8)
def _index(patterns: tuple[tuple[str, ...], ...]):
    phrases = [phrase for group in patterns for phrase in group]
    if not phrases:
        return None, None
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    return vectorizer, vectorizer.fit_transform(phrases)


class PatternLibrary:
    def __init__(self, path: Path, *, seed_path: Path = SEED_PATH):
        self.path = path
        self.seed_path = seed_path
        self._lock = RLock()
        self._fingerprint = None
        self._patterns: tuple[ScamPattern, ...] = ()

    def patterns(self) -> tuple[ScamPattern, ...]:
        with self._lock:
            source = self.path if self.path.is_file() else self.seed_path
            stats = source.stat()
            fingerprint = (source, stats.st_mtime_ns, stats.st_size)
            if fingerprint != self._fingerprint:
                rows = json.loads(source.read_text(encoding="utf-8"))
                self._patterns = tuple(ScamPattern.model_validate_json(json.dumps(row)) for row in rows)
                self._fingerprint = fingerprint
            return self._patterns

    def add_or_update_pattern(self, pattern: ScamPattern, actor: str) -> ScamPattern:
        with self._lock:
            rows = {item.pattern_id: item for item in self.patterns()}
            updated = pattern.model_copy(update={
                "title": mask_pii(pattern.title).masked_text,
                "key_phrases": [mask_pii(phrase).masked_text for phrase in pattern.key_phrases],
                "description_vi": mask_pii(pattern.description_vi).masked_text,
                "updated_by": actor, "updated_at": datetime.now(timezone.utc),
            })
            rows[updated.pattern_id] = updated
            self.path.parent.mkdir(parents=True, exist_ok=True)
            _write_list(self.path, [item.model_dump(mode="json") for item in rows.values()])
            self._fingerprint = None
            return updated

    def retrieve(self, text: str, *, patterns: tuple[ScamPattern, ...] | None = None) -> list[PatternMatch]:
        patterns = self.patterns() if patterns is None else patterns
        patterns = tuple(pattern for pattern in patterns if pattern.status == "ACTIVE")
        vectorizer, matrix = _index(tuple(tuple(pattern.key_phrases) for pattern in patterns))
        if vectorizer is None:
            return []
        similarities = (matrix @ vectorizer.transform([text]).T).toarray().ravel()
        offset = 0
        matches = []
        for pattern in patterns:
            end = offset + len(pattern.key_phrases)
            similarity = float(similarities[offset:end].max())
            offset = end
            if similarity >= MIN_SIMILARITY:
                matches.append(PatternMatch(pattern, min(1.0, similarity)))
        return sorted(matches, key=lambda match: (-match.similarity, match.pattern.pattern_id))[:3]

    def warm(self):
        self.retrieve("")
