import pytest

from src.risk_engine.pii_masker import mask_pii


@pytest.mark.parametrize(("text", "expected", "tag"), [
    ("0901234567", "[PHONE]", "PHONE"),
    ("+84 912 345 678", "[PHONE]", "PHONE"),
    ("CCCD 000012345678", "CCCD [ID_CARD]", "ID_CARD"),
    ("CMND 000123456", "CMND [ID_CARD]", "ID_CARD"),
    ("STK: 0901234567", "STK: [ACCOUNT]", "ACCOUNT"),
    ("số tài khoản 0000 1234 5678", "số tài khoản [ACCOUNT]", "ACCOUNT"),
    ("Số nhận 0000000123456789", "Số nhận [ACCOUNT]", "ACCOUNT"),
    ("mail a.test+demo@example.com", "mail [EMAIL]", "EMAIL"),
])
def test_masks_supported_pii(text, expected, tag):
    result = mask_pii(text)
    assert result.masked_text == expected
    assert result.masked_counts[tag] == 1
    assert sum(result.masked_counts.values()) == 1


def test_masks_multiple_entities_without_changing_other_text():
    result = mask_pii("Email a@example.com, liên hệ 0987654321. STK 000000123456.")
    assert result.masked_text == "Email [EMAIL], liên hệ [PHONE]. STK [ACCOUNT]."
    assert result.masked_counts == {"PHONE": 1, "ID_CARD": 0, "ACCOUNT": 1, "EMAIL": 1}
