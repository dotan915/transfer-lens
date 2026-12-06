"""Replace supported PII in free-form text before it reaches an LLM."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class MaskedMessage:
    masked_text: str
    masked_counts: dict[str, int]


EMAIL = re.compile(r"[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
CONTEXT_ACCOUNT = re.compile(
    r"(?P<label>\b(?:stk|số\s+tài\s+khoản|tài\s+khoản|số\s+tk|account)"
    r"(?:\s+ngân\s+hàng)?[\s:#=]*)"
    r"[0-9](?:[ .-]?[0-9]){7,15}(?![0-9])",
    re.I,
)
PHONE = re.compile(r"(?<![0-9])(?:\+84|0084|0)[ .-]?[35789](?:[ .-]?[0-9]){8}(?![0-9])")
IDENTITY = re.compile(r"(?<![0-9])(?:[0-9]{12}|[0-9]{9})(?![0-9])")
ACCOUNT = re.compile(r"(?<![0-9])[0-9](?:[ .-]?[0-9]){7,15}(?![0-9])")
LONG_DIGITS = re.compile(r"(?<![0-9])[0-9](?:[ .-]?[0-9]){16,}(?![0-9])")


def mask_pii(text: str) -> MaskedMessage:
    counts = dict.fromkeys(("PHONE", "ID_CARD", "ACCOUNT", "EMAIL"), 0)
    for pattern, label, replacement in (
        (EMAIL, "EMAIL", "[EMAIL]"),
        (CONTEXT_ACCOUNT, "ACCOUNT", r"\g<label>[ACCOUNT]"),
        (LONG_DIGITS, "ACCOUNT", "[ACCOUNT]"),
        (PHONE, "PHONE", "[PHONE]"),
        (IDENTITY, "ID_CARD", "[ID_CARD]"),
        (ACCOUNT, "ACCOUNT", "[ACCOUNT]"),
    ):
        text, count = pattern.subn(replacement, text)
        counts[label] += count
    return MaskedMessage(text, counts)
