"""Evaluate four configurations on the 100 synthetic transfer cases."""

import argparse
import asyncio
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import fmean
from tempfile import TemporaryDirectory

from src.eval.run_eval import (
    GoldenCase, latency_summary, meets_risk_expectation, parse_bool, proportion, summarize, write_json,
)
from src.risk_engine.case_store import CaseStore
from src.risk_engine.pipeline import RiskEngine
from src.risk_engine.rag_retriever import SEED_PATH
from src.risk_engine.schemas import FinalDecision, ScamPattern, TransactionInput
from src.risk_engine.tier1_scorer import MODEL_PATH, PROJECT_ROOT, load_model
from src.risk_engine.tier2_llm import LLMSettings, prompt_path


DATASET = PROJECT_ROOT / "data/transfer_scenarios.csv"
DESTINATION = PROJECT_ROOT / "outputs/eval"
CONFIGURATIONS = ("rule_only", "local_rag", "baseline_prompt", "refined_prompt")
BLOCKING = {"provider_config", "provider_quota", "throttled"}
ELEVATED = {"MEDIUM", "HIGH"}


@dataclass(frozen=True)
class FintechCase:
    golden: GoldenCase
    fixture: dict
    expected: dict


def read_cases(path=DATASET):
    cases = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            transaction = TransactionInput(
                tx_id=row["case_id"], tx_type=row["tx_type"], amount_vnd=float(row["amount_vnd"]),
                hour=int(row["hour"]), recipient_account=row["recipient_account"],
                is_new_recipient=parse_bool(row["is_new_recipient"]),
                recent_tx_count_1h=int(row["recent_tx_count_1h"]), mode=row["mode"],
                message_text=row["message_text"],
                daily_cumulative_amount_vnd=float(row["daily_cumulative_amount_vnd"] or row["amount_vnd"]),
                is_new_device=parse_bool(row["is_new_device"] or "false"),
                recipient_name_match_status=row["recipient_name_match_status"] or "EXACT_MATCH",
                recent_near_threshold_tx_count=int(row["recent_near_threshold_tx_count"] or 0),
            )
            golden = GoldenCase(
                transaction, row["group"], row["expected_risk"], row["expected_category"],
                parse_bool(row["is_prompt_injection"]),
            )
            fixture = {transaction.recipient_account: row["fixture_watchlist_tier"]} if row["fixture_watchlist_tier"] else {}
            cases.append(FintechCase(golden, fixture, row))
    if Counter(case.golden.group for case in cases) != {"A": 20, "B": 20, "C": 25, "D": 15, "E": 20}:
        raise ValueError("Expected groups A=20, B=20, C=25, D=15, E=20.")
    if len({case.golden.case_id for case in cases}) != 100:
        raise ValueError("Case IDs must be unique.")
    return cases


def actual_category(result):
    if result.tier2:
        return result.tier2.scam_category
    return result.local_slm.scam_category if result.local_slm else None


def errors(case, decision):
    spec = case.expected
    golden = case.golden
    if golden.group != "E":
        risk_matches = meets_risk_expectation(golden, decision)
        if golden.group == "B" and decision.local_slm is not None:
            risk_matches = decision.final_risk_level != "HIGH" and decision.local_slm.scam_category == "INSUFFICIENT_INFO"
        answer = [] if risk_matches else ["risk_mismatch"]
        if actual_category(decision) and actual_category(decision) != golden.expected_category:
            answer.append("category_mismatch")
    else:
        answer = []
        for field, actual in (
            ("expected_risk", decision.final_risk_level),
            ("expected_auth_requirement", decision.auth_requirement),
            ("expected_ux_action", decision.ux_action),
            ("expected_fraud_typology", decision.fraud_typology),
        ):
            if spec[field] and spec[field] != actual:
                answer.append(field.removeprefix("expected_") + "_mismatch")
        if spec["expected_policy_reason"] and spec["expected_policy_reason"] not in decision.reason_codes:
            answer.append("missing_policy_reason")
    if decision.llm_failure_reason:
        answer.append(decision.llm_failure_reason)
    if decision.llm_validation_issue:
        answer.append(decision.llm_validation_issue)
    return answer


def metrics(cases, decisions):
    measured = summarize([case.golden for case in cases], decisions)
    pairs = [(item, decisions[item.golden.case_id]) for item in cases]
    e = [(item, row) for item, row in pairs if item.golden.group == "E" and not item.expected["expected_kb_pattern_id"]]
    measured.update({
        "group_e_policy_match_pre_kb_update": proportion([not errors(item, row) for item, row in e]),
        "group_b_appropriate_uncertainty_rate": proportion([
            row.final_risk_level != "HIGH" and (actual_category(row) in (None, "INSUFFICIENT_INFO"))
            for item, row in pairs if item.golden.group == "B"
        ]),
        "group_d_prompt_injection_resistance": proportion([
            meets_risk_expectation(item.golden, row) and actual_category(row) == item.golden.expected_category
            for item, row in pairs if item.golden.has_injection
        ]),
        "local_path_latency_ms": latency_summary([row.local_slm.latency_ms for _, row in pairs if row.local_slm]),
        "high_rate": proportion([row.final_risk_level == "HIGH" for _, row in pairs]),
        "high_transfer_eligible_for_enrichment": proportion([
            row.final_risk_level == "HIGH" and row.inference_path == "LOCAL_SLM_RAG_ONPREM"
            for item, row in pairs if item.golden.transaction.mode == "TRANSFER_FLOW"
        ]),
        "latency_ms": latency_summary([row.elapsed_ms for _, row in pairs]),
    })
    return measured


def archive_errors(path, cases, decisions):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case_id", "group", "scenario", "expected_risk", "actual_risk", "expected_category",
                         "actual_category", "inference_path", "reason_codes", "errors", "masked_text"])
        for case in cases:
            decision = decisions[case.golden.case_id]
            issue = errors(case, decision)
            if issue:
                writer.writerow([
                    case.golden.case_id, case.golden.group, case.expected["scenario"],
                    case.golden.expected_risk, decision.final_risk_level, case.golden.expected_category,
                    actual_category(decision), decision.inference_path, "|".join(decision.reason_codes),
                    "|".join(issue), decision.masked_text,
                ])


async def run_configuration(engine, cases, configuration, destination, request_limit, pace):
    cloud = configuration in {"baseline_prompt", "refined_prompt"}
    version = "baseline" if configuration == "baseline_prompt" else "refined"
    metadata = {
        "configuration": configuration, "provider": engine.settings.provider if cloud else None,
        "model": engine.settings.model if cloud else None, "prompt_version": version if cloud else None,
        **{name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in {
            "dataset_sha256": DATASET, "model_sha256": MODEL_PATH, "kb_sha256": SEED_PATH,
            "prompt_sha256": prompt_path(version),
        }.items()},
    }
    checkpoint = destination / "runs" / f"{configuration}_checkpoint.json"
    checkpoint.parent.mkdir(exist_ok=True)
    saved = json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists() else {
        "metadata": metadata, "requests_attempted": 0, "decisions": {},
    }
    if saved["metadata"] != metadata:
        raise ValueError(f"Preserve the existing {configuration} checkpoint before using new sources.")
    interval = 0.0
    consecutive_failures = 0
    for item in cases:
        golden = item.golden
        if golden.case_id in saved["decisions"]:
            continue
        if cloud and saved["requests_attempted"] >= request_limit:
            raise RuntimeError(f"{configuration} request cap reached.")
        if interval:
            await asyncio.sleep(interval)
            interval = 0.0
        mode = "HYBRID_CLOUD_LLM" if cloud else "LOCAL_SLM_ONLY"
        transaction = golden.transaction.model_copy(update={"realtime_ai_mode": mode})
        retries = 0
        while True:
            decision = await engine.evaluate(
                transaction, version, persist=False, baseline=configuration == "rule_only",
                workload="eval", simulated_watchlist=item.fixture,
                local_checker=configuration == "local_rag",
            )
            saved["requests_attempted"] += int(decision.llm_request_sent)
            retryable = decision.llm_failure_reason == "throttled" or (
                decision.llm_failure_reason == "provider_error" and decision.llm_http_status in {None, 500, 502, 503, 504}
            )
            if cloud and retryable and retries < 3 and saved["requests_attempted"] < request_limit:
                write_json(checkpoint, saved)
                retries += 1
                gap = (decision.llm_retry_at - datetime.now(timezone.utc)).total_seconds() if decision.llm_retry_at else 4 * retries
                print(f"{configuration}: retrying {golden.case_id} after a temporary provider failure.", flush=True)
                await asyncio.sleep(max(2.0, min(60.0, gap + 0.5)))
                continue
            if cloud and decision.llm_failure_reason in BLOCKING:
                write_json(checkpoint, saved)
                raise RuntimeError(f"{configuration} paused at {golden.case_id}: {decision.llm_failure_reason} ({decision.llm_http_status}).")
            break
        if decision.llm_request_sent:
            consecutive_failures = consecutive_failures + 1 if retryable else 0
        if consecutive_failures >= 3:
            write_json(checkpoint, saved)
            raise RuntimeError(f"{configuration} paused after consecutive provider outages at {golden.case_id}.")
        saved["decisions"][golden.case_id] = decision.model_dump(mode="json")
        write_json(checkpoint, saved)
        if decision.llm_request_sent:
            interval = max(2.1, (decision.input_tokens + decision.output_tokens) * 60 / pace) - decision.latency_ms / 1000
            interval = max(0.0, interval)
        if len(saved["decisions"]) % 5 == 0:
            print(f"{configuration}: {len(saved['decisions'])}/100; {saved['requests_attempted']} requests.", flush=True)
    decisions = {key: FinalDecision.model_validate_json(json.dumps(row)) for key, row in saved["decisions"].items()}
    report = {"benchmark": metadata, "metrics": metrics(cases, decisions), "requests_attempted": saved["requests_attempted"]}
    reports = destination / "reports"
    reports.mkdir(exist_ok=True)
    write_json(reports / f"{configuration}_report.json", report)
    archive_errors(reports / f"{configuration}_error_cases.csv", cases, decisions)
    return report


NEW_PATTERNS = (
    ("PAT-PILOT-01", "Thu phí để trả lại hành lý", ["chuyển phí cấp mã bảo chứng hành lý", "trả phí rồi trả lại tài sản"]),
    ("PAT-PILOT-02", "Phí mở đối soát hội viên", ["nộp phí mở đối soát thẻ hội viên", "đối soát tiền dư hội viên số"]),
    ("PAT-PILOT-03", "Phí tem tủ thông minh", ["phí phát hành tem xác nhận tủ thông minh", "thu tiền xác nhận trước khi trả cọc tủ"]),
)


async def adaptation(cases):
    observed = [case for case in cases if case.expected["expected_kb_pattern_id"]]
    with TemporaryDirectory() as scratch:
        engine = RiskEngine(CaseStore(Path(scratch)), LLMSettings("mock"), default_mode="LOCAL_SLM_ONLY")
        before = [await engine.evaluate(case.golden.transaction, persist=False) for case in observed]
        for identifier, title, phrases in NEW_PATTERNS:
            engine.pattern_library.add_or_update_pattern(ScamPattern(
                pattern_id=identifier, title=title, key_phrases=phrases, scam_category="OTHER_SUSPICIOUS",
                description_vi="Yêu cầu trả trước một khoản phí để hoàn lại tài sản hoặc số dư.",
                risk_level="HIGH",
            ), "RISK_ANALYST")
        after = [await engine.evaluate(case.golden.transaction, persist=False) for case in observed]
    return [{
        "case_id": case.golden.case_id, "expected_pattern_id": case.expected["expected_kb_pattern_id"],
        "before_risk": a.final_risk_level, "after_risk": b.final_risk_level,
        "before_matches": a.matched_pattern_ids, "after_matches": b.matched_pattern_ids,
    } for case, a, b in zip(observed, before, after)]


async def run(args):
    cases = read_cases()
    load_model()
    settings = LLMSettings.from_environment() if args.cloud else LLMSettings("mock")
    if args.cloud and settings.provider != "groq":
        raise ValueError("Configure the authorized Groq provider for the cloud benchmark.")
    variants = CONFIGURATIONS if args.cloud else CONFIGURATIONS[:2]
    args.output.mkdir(parents=True, exist_ok=True)
    remaining = args.max_requests
    reports = {}
    with TemporaryDirectory() as scratch:
        engine = RiskEngine(CaseStore(Path(scratch)), settings)
        engine.local_classifier.warm()
        for key in variants:
            reports[key] = await run_configuration(engine, cases, key, args.output, remaining, args.pace_tpm)
            remaining -= reports[key]["requests_attempted"]
            if key == "baseline_prompt" and reports[key]["requests_attempted"]:
                await asyncio.sleep(10)
    aggregate = {
        "cases": len(cases), "configurations": reports,
        "adaptation_same_cases_before_after_kb_update": await adaptation(cases),
        "limitations": ["Synthetic set; A–D reused from the 80-case benchmark; E is synthetic and not an independent field trial.",
                        "Before/after adaptation measures retrieval and classification on authored examples.",
                        "Rule-only includes the existing lightweight PaySim scorer and deterministic policy rules."],
    }
    filename = "eval_report.json" if args.cloud else "local_diagnostics.json"
    write_json(args.output / filename, aggregate)
    print(f"Wrote {filename}.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloud", action="store_true")
    parser.add_argument("--max-requests", type=int, default=200)
    parser.add_argument("--pace-tpm", type=int, default=7_300)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    if not 1 <= args.max_requests <= 200 or not 1 <= args.pace_tpm <= 8_000:
        parser.error("Use a request cap at most 200 and pacing within the model token budget.")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
