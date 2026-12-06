"""Route transactions using the PaySim model and demo-specific signals."""

from functools import lru_cache
from pathlib import Path

import joblib

from . import reason_codes as reasons
from .schemas import Tier1Result, TransactionInput, WatchlistTier
from .tier1_features import MODEL_FEATURES, make_features


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "outputs/eda/tier1_model.joblib"
NEW_RECIPIENT_POINTS = 8
FREQUENT_ACTIVITY_POINTS = 12
SINGLE_BIOMETRIC_LIMIT = 10_000_000
DAILY_BIOMETRIC_LIMIT = 20_000_000
NEAR_LIMIT_MINIMUM = 8_000_000


def score_fintech_transaction(
    transaction: TransactionInput, watchlist: dict[str, WatchlistTier],
) -> Tier1Result:
    tier = watchlist.get(transaction.recipient_account)
    block_reason = {
        "A05_HARD_BLACKLIST": reasons.RC_A05_HARD_BLOCK,
        "SUPERVISOR_HARD_BLACKLIST": reasons.RC_SUPERVISOR_HARD_BLOCK,
    }.get(tier)
    if block_reason:
        return Tier1Result(
            tier1_score=100.0, tier1_level="HIGH", is_watchlisted=True,
            triggered_signals=["WATCHLIST_MATCH"], should_call_ai=False,
            watchlist_tier=tier, hard_block=True, reason_codes=[block_reason],
        )

    base = score_transaction(transaction, set())
    codes = []
    level = base.tier1_level
    biometric = transaction.mode == "TRANSFER_FLOW" and (
        transaction.amount_vnd > SINGLE_BIOMETRIC_LIMIT
        or transaction.daily_cumulative_amount_vnd > DAILY_BIOMETRIC_LIMIT
        or transaction.is_new_device
    )
    if biometric:
        codes.append(reasons.RC_BIOMETRIC_STEPUP_2345)
    if tier == "SIMO_WARNING_LIST":
        codes.append(reasons.RC_SIMO_WARNING)
    if tier == "INTERNAL_WATCHLIST":
        codes.append(reasons.RC_INTERNAL_WATCHLIST)
    if transaction.mode == "TRANSFER_FLOW":
        if (
            NEAR_LIMIT_MINIMUM <= transaction.amount_vnd < SINGLE_BIOMETRIC_LIMIT
            and transaction.recent_near_threshold_tx_count >= 2
        ):
            codes.append(reasons.RC_SMURFING_2345)
        if transaction.recipient_name_match_status != "EXACT_MATCH":
            codes.append(reasons.RC_COP_NAME_MISMATCH)
        if transaction.is_new_recipient and transaction.amount_vnd > SINGLE_BIOMETRIC_LIMIT:
            codes.append(reasons.RC_NEW_RECIPIENT_HIGH_AMT)
    if tier == "INTERNAL_WATCHLIST" or reasons.RC_SMURFING_2345 in codes or (
        transaction.mode == "TRANSFER_FLOW" and transaction.recipient_name_match_status == "NO_MATCH"
    ):
        level = "HIGH"
    elif any(code != reasons.RC_BIOMETRIC_STEPUP_2345 for code in codes) and level == "LOW":
        level = "MEDIUM"
    return base.model_copy(update={
        "tier1_score": 100.0 if tier == "INTERNAL_WATCHLIST" else base.tier1_score,
        "tier1_level": level, "is_watchlisted": tier is not None, "watchlist_tier": tier,
        "triggered_signals": [*base.triggered_signals, *(["WATCHLIST_MATCH"] if tier else [])],
        "should_call_ai": transaction.mode == "SCAM_CHECKER" or level != "LOW",
        "auth_requirement": "BIOMETRIC_REQUIRED" if biometric else "OTP_STANDARD",
        "reason_codes": codes,
    })


@lru_cache(maxsize=1)
def load_model():
    artifact = joblib.load(MODEL_PATH)
    if tuple(artifact["features"]) != MODEL_FEATURES:
        raise ValueError("The Tier 1 model feature contract does not match this application.")
    return artifact


def score_transaction(transaction: TransactionInput, watchlist: set[str]) -> Tier1Result:
    if transaction.recipient_account and transaction.recipient_account in watchlist:
        return Tier1Result(
            tier1_score=100.0, tier1_level="HIGH", is_watchlisted=True,
            triggered_signals=["WATCHLIST_MATCH"], should_call_ai=True,
        )

    artifact = load_model()
    signals = []
    score = 0.0
    if transaction.tx_type in ("TRANSFER", "CASH_OUT"):
        features = make_features(
            [transaction.amount_vnd], [transaction.hour], [transaction.tx_type == "CASH_OUT"],
        )
        score = float(artifact["model"].predict_proba(features)[0, 1] * 100)
        if score >= artifact["thresholds"]["THRESHOLD_MEDIUM"]:
            signals.append("PAYSIM_MODEL_ELEVATED")
    if transaction.is_new_recipient and transaction.recipient_account:
        score += NEW_RECIPIENT_POINTS
        signals.append("NEW_RECIPIENT")
    if transaction.recent_tx_count_1h >= 3:
        score += FREQUENT_ACTIVITY_POINTS
        signals.append("HIGH_RECENT_ACTIVITY")
    if transaction.hour < 6 and transaction.tx_type in ("TRANSFER", "CASH_OUT"):
        signals.append("OVERNIGHT_HOUR")

    thresholds = artifact["thresholds"]
    level = "LOW"
    if score >= thresholds["THRESHOLD_HIGH"]:
        level = "HIGH"
    elif score >= thresholds["THRESHOLD_MEDIUM"]:
        level = "MEDIUM"
    return Tier1Result(
        tier1_score=min(score, 100.0),
        tier1_level=level,
        is_watchlisted=False,
        triggered_signals=signals,
        should_call_ai=transaction.mode == "SCAM_CHECKER" or level != "LOW",
    )
