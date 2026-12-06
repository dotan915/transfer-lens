"""Persist demo activity and reconcile the watchlist from confirmed cases."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import tempfile

from .pii_masker import mask_pii
from .schemas import (
    ActorRole, AnalystAction, AuditLogEntry, CaseEvent, CaseRecord, FinalDecision,
    OpsAction, TransactionInput, UserAction, WatchlistTier,
)


class CaseConflict(ValueError):
    pass


def watchlist_by_tier(entries: list[dict]) -> dict[str, WatchlistTier]:
    return {row["recipient_account"]: row.get("tier", "INTERNAL_WATCHLIST") for row in entries}


def _audit(case: CaseRecord, action: str, role, previous_status, note: str = "") -> None:
    case.audit_log.append(AuditLogEntry(
        sequence=len(case.audit_log) + 1, action=action, actor_role=role,
        at=datetime.now(timezone.utc), previous_status=previous_status, next_status=case.status, note=note,
    ))


def _read_list(path: Path) -> list:
    if not path.exists():
        return []
    result = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(result, list):
        raise ValueError(f"{path.name} must contain a JSON list.")
    return result


def _write_list(path: Path, values: list) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(values, temporary_file, ensure_ascii=False, indent=2, allow_nan=False)
            temporary_file.write("\n")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


class CaseStore:
    def __init__(self, directory: Path):
        self.directory = directory
        self.cases_path = directory / "cases.json"
        self.watchlist_path = directory / "watchlist.json"

    @contextmanager
    def _locked(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        with (self.directory / ".state.lock").open("a+b") as handle:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield
            finally:
                handle.seek(0)
                if os.name == "nt":
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle, fcntl.LOCK_UN)

    def _read_cases(self) -> list[CaseRecord]:
        return [CaseRecord.model_validate_json(json.dumps(row)) for row in _read_list(self.cases_path)]

    def _write_cases(self, cases: list[CaseRecord]) -> None:
        _write_list(self.cases_path, [case.model_dump(mode="json") for case in cases])

    def _watchlist(self, cases: list[CaseRecord]) -> list[dict]:
        current = _read_list(self.watchlist_path)
        accounts = {entry["recipient_account"]: entry.copy() for entry in current}
        for case in cases:
            account = case.transaction.recipient_account
            if not account:
                continue
            actions = {entry.action for entry in case.audit_log}
            current_tier = accounts.get(account, {}).get("tier")
            if "APPROVE_HARD_BLACKLIST" in actions and current_tier not in (
                "A05_HARD_BLACKLIST", "SUPERVISOR_HARD_BLACKLIST",
            ):
                accounts[account] = {
                    "recipient_account": account, "source": "SUPERVISOR_APPROVAL", "case_id": case.case_id,
                    "tier": "SUPERVISOR_HARD_BLACKLIST", "simulated": True,
                }
            elif account not in accounts and (
                case.status == "CONFIRMED_SCAM" or actions.intersection({"ADD_INTERNAL_WATCHLIST", "CONFIRMED_SCAM"})
            ):
                accounts[account] = {
                    "recipient_account": account, "source": "CONFIRMED_SCAM", "case_id": case.case_id,
                    "tier": "INTERNAL_WATCHLIST", "simulated": True,
                }
        updated = list(accounts.values())
        if updated != current:
            _write_list(self.watchlist_path, updated)
        return updated

    def snapshot(self) -> tuple[list[CaseRecord], list[dict]]:
        with self._locked():
            cases = self._read_cases()
            return cases, self._watchlist(cases)

    def find_evaluation(self, transaction: TransactionInput) -> tuple[FinalDecision | None, dict[str, WatchlistTier]]:
        cases, watchlist = self.snapshot()
        existing = next((case for case in cases if case.case_id == transaction.tx_id), None)
        if existing is not None and existing.transaction != transaction:
            raise CaseConflict("This transaction ID is already associated with a different request.")
        return (
            existing.decision if existing is not None else None,
            watchlist_by_tier(watchlist),
        )

    def save_evaluation(self, transaction: TransactionInput, decision: FinalDecision) -> FinalDecision:
        with self._locked():
            cases = self._read_cases()
            for case in cases:
                if case.case_id == transaction.tx_id:
                    if case.transaction != transaction:
                        raise CaseConflict("This transaction ID is already associated with a different request.")
                    return case.decision

            watchlist = self._watchlist(cases)
            tiers = watchlist_by_tier(watchlist)
            current_tier = tiers.get(transaction.recipient_account)
            if current_tier and current_tier != decision.tier1.watchlist_tier and (
                transaction.realtime_ai_mode or not decision.tier1.is_watchlisted
            ):
                # A confirmation can land while semantic analysis is in progress.
                from .tier1_scorer import score_fintech_transaction, score_transaction

                if transaction.realtime_ai_mode:
                    refreshed = score_fintech_transaction(transaction, tiers)
                    delta = {
                        "tier1": refreshed, "auth_requirement": refreshed.auth_requirement,
                        "reason_codes": list(dict.fromkeys([*refreshed.reason_codes, *decision.reason_codes])),
                    }
                    if refreshed.hard_block:
                        delta.update(final_risk_level="HIGH", ux_action="HARD_BLOCK",
                                     fraud_typology="SANCTION_BLACKLIST", async_ops_enrichment_status="DISABLED")
                    elif refreshed.tier1_level == "HIGH":
                        delta.update(final_risk_level="HIGH", ux_action="STEP_UP_HIGH_RISK")
                    elif decision.final_risk_level == "LOW" and refreshed.tier1_level == "MEDIUM":
                        delta.update(final_risk_level="MEDIUM", ux_action="SOFT_WARNING")
                else:
                    refreshed = score_transaction(transaction, set(tiers))
                    delta = {"tier1": refreshed, "final_risk_level": "HIGH", "ux_action": "STEP_UP_HIGH_RISK"}
                decision = decision.model_copy(update=delta)
            case = CaseRecord(
                case_id=decision.case_id, created_at=datetime.now(timezone.utc),
                transaction=transaction, decision=decision,
                status="OPEN" if decision.final_risk_level == "HIGH" else "LOGGED",
            )
            _audit(case, "EVALUATED", "SYSTEM", None)
            cases.append(case)
            self._write_cases(cases)
            return decision

    def add_user_action(self, case_id: str, action: UserAction) -> CaseRecord:
        return self._record_action(case_id, action, "", analyst=False)

    def update_case_decision(self, case_id: str, action: AnalystAction, note: str = "") -> CaseRecord:
        return self._record_action(case_id, action, mask_pii(note).masked_text, analyst=True)

    def apply_ops_action(self, case_id: str, action: OpsAction, actor: ActorRole, note: str = "") -> CaseRecord:
        required_actor = "RISK_SUPERVISOR" if action == "APPROVE_HARD_BLACKLIST" else "RISK_ANALYST"
        if actor != required_actor:
            raise PermissionError("This role cannot perform the requested review action.")
        transitions = {
            "START_REVIEW": ({"OPEN"}, "UNDER_REVIEW"),
            "MARK_FALSE_POSITIVE": ({"OPEN", "UNDER_REVIEW"}, "FALSE_POSITIVE_CLEARED"),
            "ADD_INTERNAL_WATCHLIST": ({"OPEN", "UNDER_REVIEW"}, "CONFIRMED_SCAM_WATCHLIST"),
            "PROPOSE_HARD_BLACKLIST": ({"OPEN", "UNDER_REVIEW"}, "PENDING_SUPERVISOR_APPROVAL"),
            "APPROVE_HARD_BLACKLIST": ({"PENDING_SUPERVISOR_APPROVAL"}, "CONFIRMED_HARD_BLACKLIST"),
        }
        with self._locked():
            cases = self._read_cases()
            case = next((record for record in cases if record.case_id == case_id), None)
            if case is None:
                raise KeyError(case_id)
            allowed, target = transitions[action]
            if (case.status == target or case.status == "DISPUTE_HANDED_OFF") and any(
                entry.action == action and entry.actor_role == actor for entry in case.audit_log
            ):
                self._watchlist(cases)
                return case
            if case.status not in allowed:
                raise CaseConflict("The current case status does not allow this action.")
            if not case.transaction.recipient_account and action in (
                "ADD_INTERNAL_WATCHLIST", "PROPOSE_HARD_BLACKLIST", "APPROVE_HARD_BLACKLIST",
            ):
                raise CaseConflict("A simulated recipient account is required.")
            previous = case.status
            case.status = target
            _audit(case, action, actor, previous, mask_pii(note).masked_text)
            self._write_cases(cases)
            self._watchlist(cases)
            return case

    def create_dispute_handoff(self, case_id: str, actor: ActorRole) -> CaseRecord:
        if actor != "RISK_SUPERVISOR":
            raise PermissionError("Only the simulator supervisor can prepare a handoff.")
        with self._locked():
            cases = self._read_cases()
            case = next((record for record in cases if record.case_id == case_id), None)
            if case is None:
                raise KeyError(case_id)
            if case.dispute_handoff_id:
                return case
            if case.status not in {"CONFIRMED_SCAM", "CONFIRMED_SCAM_WATCHLIST", "CONFIRMED_HARD_BLACKLIST"}:
                raise CaseConflict("Only a confirmed case can receive a simulated handoff.")
            previous = case.status
            case.status = "DISPUTE_HANDED_OFF"
            today = datetime.now(timezone.utc).strftime("%Y%m%d")
            case.dispute_handoff_id = f"DISP-{today}-{secrets.token_hex(4).upper()}"
            _audit(case, "CREATE_DISPUTE_HANDOFF", actor, previous)
            self._write_cases(cases)
            return case

    def claim_enrichment(self, case_id: str) -> CaseRecord | None:
        with self._locked():
            cases = self._read_cases()
            case = next((row for row in cases if row.case_id == case_id), None)
            if case is None or case.decision.async_ops_enrichment_status != "QUEUED":
                return None
            case.decision.async_ops_enrichment_status = "RUNNING"
            _audit(case, "ENRICHMENT_STARTED", "SYSTEM", case.status)
            self._write_cases(cases)
            return case

    def finish_enrichment(self, case_id: str, summary: str | None) -> None:
        with self._locked():
            cases = self._read_cases()
            case = next((row for row in cases if row.case_id == case_id), None)
            if case is None or case.decision.async_ops_enrichment_status != "RUNNING":
                return
            case.async_ops_summary_vi = mask_pii(summary).masked_text if summary else None
            case.decision.async_ops_enrichment_status = "COMPLETED" if summary else "FAILED"
            _audit(case, f"ENRICHMENT_{case.decision.async_ops_enrichment_status}", "SYSTEM", case.status)
            self._write_cases(cases)

    def _record_action(self, case_id: str, action: AnalystAction | UserAction, note: str, analyst: bool) -> CaseRecord:
        with self._locked():
            cases = self._read_cases()
            case = next((record for record in cases if record.case_id == case_id), None)
            if case is None:
                raise KeyError(case_id)
            previous_status = case.status
            if analyst:
                if case.status == action:
                    self._watchlist(cases)
                    return case
                if case.status != "OPEN":
                    raise CaseConflict("Only an open case can receive an analyst decision.")
                case.status = action
            elif any(event.action == action for event in case.history):
                return case
            elif action == "PROCEEDED_ANYWAY" and case.decision.ux_action == "HARD_BLOCK":
                raise CaseConflict("A hard-blocked simulated transfer cannot continue.")
            elif action == "REPORTED_SCAM" and case.status == "LOGGED":
                case.status = "OPEN"
            case.history.append(CaseEvent(action=action, at=datetime.now(timezone.utc), note=note))
            _audit(case, action, "RISK_ANALYST" if analyst else "END_USER", previous_status, note)
            self._write_cases(cases)
            if action == "CONFIRMED_SCAM":
                self._watchlist(cases)
            return case
