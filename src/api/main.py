"""Local demo HTTP API for the suspicious transfer guard."""

from collections import Counter, defaultdict
from contextlib import asynccontextmanager
import csv
import hmac
import json
import os
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from pydantic import Field

from src.risk_engine.case_store import CaseConflict, CaseStore
from src.risk_engine.pii_masker import mask_pii
from src.risk_engine.pipeline import RiskEngine, configured_mode, default_store
from src.risk_engine.schemas import (
    AILevel, ActorRole, AnalystAction, CaseRecord, CaseStatus, Contract, FinalDecision, OpsAction,
    ScamPattern, TransactionInput, UserAction,
)
from src.risk_engine.tier1_scorer import PROJECT_ROOT, load_model
from src.risk_engine.tier2_llm import LLMSettings, normalize_prompt_version


class UserActionInput(Contract):
    action: UserAction


class AnalystDecisionInput(Contract):
    action: AnalystAction | OpsAction
    actor_role: ActorRole = "RISK_ANALYST"
    note: str = Field(default="", max_length=600)


class RoleInput(Contract):
    actor_role: ActorRole = "RISK_ANALYST"


class PatternInput(RoleInput):
    pattern: ScamPattern


def _case_digest(case: CaseRecord) -> dict:
    return {
        "case_id": case.case_id, "created_at": case.created_at, "status": case.status,
        "risk_level": case.decision.final_risk_level,
    }


def _json_report(directory: Path, name: str) -> dict | None:
    path = directory / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _counts_report(directory: Path, name: str) -> dict[str, int]:
    path = directory / name
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return dict(Counter(
            reason for row in csv.DictReader(stream) for reason in row["errors"].split("|") if reason
        ))


def evaluation_reports(reports: Path) -> dict:
    history = reports / "historical"
    return {
        "eval_report": _json_report(reports, "eval_report.json"),
        "unit_economics": _json_report(reports, "unit_economics.json"),
        "historical": {
            "baseline_prompt": _json_report(history, "baseline_prompt_report.json"),
            "refined_prompt": _json_report(history, "refined_prompt_report.json"),
            "unit_economics": _json_report(history, "unit_economics.json"),
            "error_counts": {
                name: _counts_report(history, f"{name}_errors.csv")
                for name in ("baseline_prompt", "refined_prompt")
            },
        },
    }


def _share(numerator: int, denominator: int) -> dict:
    return {
        "numerator": numerator, "denominator": denominator,
        "rate": numerator / denominator if denominator else None,
    }


def _telemetry(cases: list[CaseRecord], watchlist: list[dict]) -> dict:
    high_transfers = [
        case for case in cases
        if case.transaction.mode == "TRANSFER_FLOW" and case.decision.final_risk_level == "HIGH"
    ]
    attempted = [case for case in cases if case.decision.ai_attempted]
    return {
        "total_cases": len(cases),
        "open_cases": sum(case.status == "OPEN" for case in cases),
        "watchlist_entries": len(watchlist),
        "risk_counts": dict(Counter(case.decision.final_risk_level for case in cases)),
        "high_cancellation_rate": _share(sum(
            any(event.action == "CANCELLED_TRANSFER" for event in case.history) for case in high_transfers
        ), len(high_transfers)),
        "reported_false_positive_rate": _share(sum(
            any(event.action == "REPORTED_FALSE_POSITIVE" for event in case.history) for case in cases
        ), len(cases)),
        "fallback_rate": _share(sum(case.decision.fallback_triggered for case in attempted), len(attempted)),
        "p95_latency_ms": float(np.percentile([case.decision.latency_ms for case in cases], 95)) if cases else None,
        "fraud_typologies": dict(Counter(case.decision.fraud_typology for case in cases)),
        "biometric_rate": _share(sum(
            case.decision.auth_requirement == "BIOMETRIC_REQUIRED" for case in cases if case.transaction.mode == "TRANSFER_FLOW"
        ), sum(case.transaction.mode == "TRANSFER_FLOW" for case in cases)),
    }


def create_app(
    store: CaseStore | None = None, settings: LLMSettings | None = None,
    reports: Path = PROJECT_ROOT / "outputs/eval", *, async_enrichment: bool | None = None,
) -> FastAPI:
    store = store or default_store()
    settings = settings or LLMSettings.from_environment()
    prompt_version = normalize_prompt_version(os.getenv("GUARD_PROMPT_VERSION", "refined"))
    if async_enrichment is None:
        async_enrichment = os.getenv("GUARD_ASYNC_CLOUD_ENRICHMENT") == "1"
    engine = RiskEngine(store, settings, default_mode=configured_mode(), async_enrichment_enabled=async_enrichment)
    role_tokens = {
        "RISK_ANALYST": os.getenv("GUARD_RISK_ANALYST_TOKEN", ""),
        "RISK_SUPERVISOR": os.getenv("GUARD_RISK_SUPERVISOR_TOKEN", ""),
    }
    if any(role_tokens.values()) and (not all(role_tokens.values()) or len(set(role_tokens.values())) != 2):
        raise ValueError("Configure two distinct server credentials for Risk Ops roles.")

    def require_role(role: ActorRole, authorization: str | None):
        token = role_tokens[role]
        if token and not hmac.compare_digest(authorization or "", f"Bearer {token}"):
            raise HTTPException(status_code=403, detail="The requested role is not authorized.")

    async def enrich(case_id: str):
        record = store.claim_enrichment(case_id)
        if record is None:
            return
        summary = None
        try:
            result, _ = await engine.analyze_cloud(mask_pii(record.decision.masked_text), prompt_version, use_rag=True)
            if result.result:
                summary = result.result.ops_summary_vi
        finally:
            store.finish_enrichment(case_id, summary)

    @asynccontextmanager
    async def lifespan(_api: FastAPI):
        load_model()
        engine.local_classifier.warm()
        yield

    api = FastAPI(title="Transfer Lens – AI Transfer Guard Demo", version="0.4.0", lifespan=lifespan)
    origins = [
        origin.strip() for origin in os.getenv(
            "GUARD_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",") if origin.strip()
    ]
    api.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type", "Authorization"])

    @api.get("/api/health")
    def health():
        return {"status": "ok", "provider": settings.provider, "prompt_version": prompt_version,
                "realtime_ai_mode": engine.default_mode, "async_enrichment_enabled": async_enrichment}

    @api.post("/api/evaluate", response_model=FinalDecision)
    async def evaluate(transaction: TransactionInput, tasks: BackgroundTasks) -> FinalDecision:
        try:
            result = await engine.evaluate(transaction, prompt_version)
            if result.async_ops_enrichment_status == "QUEUED":
                tasks.add_task(enrich, result.case_id)
            return result
        except CaseConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @api.post("/api/cases/{case_id}/user-action", response_model=CaseRecord)
    def user_action(case_id: str, body: UserActionInput) -> CaseRecord:
        try:
            return store.add_user_action(case_id, body.action)
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Case not found.") from error
        except CaseConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @api.get("/api/cases")
    def list_cases(
        response: Response,
        status: Annotated[CaseStatus | None, Query()] = None,
        risk_level: Annotated[AILevel | None, Query()] = None,
    ):
        response.headers["Cache-Control"] = "no-store"
        cases, watchlist = store.snapshot()
        ordered = sorted(cases, key=lambda case: case.created_at, reverse=True)
        by_recipient = defaultdict(list)
        for case in ordered:
            if case.transaction.recipient_account:
                by_recipient[case.transaction.recipient_account].append(_case_digest(case))
        selected = [
            case for case in ordered
            if (case.status != "LOGGED" if status is None else case.status == status)
            and (risk_level is None or case.decision.final_risk_level == risk_level)
        ]
        rows = []
        for case in selected:
            account = case.transaction.recipient_account
            rows.append({
                **case.model_dump(mode="json"),
                "recipient_history": [entry for entry in by_recipient[account] if entry["case_id"] != case.case_id][:5],
            })
        return {"cases": rows, "watchlist": watchlist}

    @api.post("/api/cases/{case_id}/ops-decision", response_model=CaseRecord)
    def ops_decision(case_id: str, body: AnalystDecisionInput, authorization: Annotated[str | None, Header()] = None) -> CaseRecord:
        require_role(body.actor_role, authorization)
        try:
            if body.action in ("CONFIRMED_SCAM", "FALSE_POSITIVE"):
                if body.actor_role != "RISK_ANALYST":
                    raise PermissionError("Only an analyst may issue this review decision.")
                return store.update_case_decision(case_id, body.action, body.note)
            return store.apply_ops_action(case_id, body.action, body.actor_role, body.note)
        except PermissionError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Case not found.") from error
        except CaseConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @api.get("/api/dashboard-summary")
    def dashboard_summary(response: Response):
        response.headers["Cache-Control"] = "no-store"
        cases, watchlist = store.snapshot()
        return {
            "live": _telemetry(cases, watchlist),
            **evaluation_reports(reports),
        }

    @api.post("/api/cases/{case_id}/dispute-handoff", response_model=CaseRecord)
    def dispute_handoff(case_id: str, body: RoleInput, authorization: Annotated[str | None, Header()] = None):
        require_role(body.actor_role, authorization)
        try:
            return store.create_dispute_handoff(case_id, body.actor_role)
        except PermissionError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Case not found.") from error
        except CaseConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @api.get("/api/patterns")
    def patterns():
        return engine.pattern_library.patterns()

    @api.post("/api/patterns", response_model=ScamPattern)
    def update_pattern(body: PatternInput, authorization: Annotated[str | None, Header()] = None):
        require_role(body.actor_role, authorization)
        if body.actor_role != "RISK_ANALYST":
            raise HTTPException(status_code=403, detail="Only an analyst may edit the simulated pattern library.")
        pattern = engine.pattern_library.add_or_update_pattern(body.pattern, body.actor_role)
        engine.local_classifier.warm()
        return pattern

    return api


local_data = os.getenv("GUARD_DATA_DIR")
app = create_app(store=CaseStore(Path(local_data)) if local_data else None)
