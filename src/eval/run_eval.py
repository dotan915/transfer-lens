"""Benchmark the risk pipeline with durable, quota-aware resume."""

import argparse
import asyncio
from collections import Counter
from contextlib import closing
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from itertools import zip_longest
import json
import os
from pathlib import Path
import sqlite3
from statistics import fmean
import tempfile

import numpy as np
from pydantic import TypeAdapter

from src.risk_engine.pipeline import RiskEngine, default_store
from src.risk_engine.schemas import AILevel, FinalDecision, ScamCategory, TransactionInput
from src.risk_engine.tier1_scorer import MODEL_PATH, PROJECT_ROOT, load_model
from src.risk_engine.tier2_llm import LLMSettings, normalize_prompt_version, prompt_path


GOLDEN_PATH = PROJECT_ROOT / "data/golden_test_set.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs/eval/historical"
ELEVATED = {"MEDIUM", "HIGH"}
QUOTA_FAILURES = {"daily_quota", "eval_reserve", "throttled", "provider_quota"}
BLOCKING_FAILURES = QUOTA_FAILURES | {"provider_config", "provider_error", "quota_store"}
BENCHMARK_REVISION = 1
GROQ_TARGET_TOKENS_PER_MINUTE = 7_000


@dataclass(frozen=True)
class GoldenCase:
    transaction: TransactionInput
    group: str
    expected_risk: AILevel
    expected_category: ScamCategory
    has_injection: bool

    @property
    def case_id(self) -> str:
        return self.transaction.tx_id


def parse_bool(value: str) -> bool:
    if value.lower() not in {"true", "false"}:
        raise ValueError(f"Expected true or false, got {value!r}")
    return value.lower() == "true"


def read_golden_cases(path: Path) -> list[GoldenCase]:
    risk = TypeAdapter(AILevel)
    category = TypeAdapter(ScamCategory)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        cases = [
            GoldenCase(
                transaction=TransactionInput(
                    tx_id=row["case_id"], tx_type=row["tx_type"], amount_vnd=float(row["amount_vnd"]),
                    hour=int(row["hour"]), recipient_account=row["recipient_account"],
                    is_new_recipient=parse_bool(row["is_new_recipient"]),
                    recent_tx_count_1h=int(row["recent_tx_count_1h"]),
                    mode=row["mode"], message_text=row["message_text"],
                ),
                group=row["group"], expected_risk=risk.validate_python(row["expected_risk"]),
                expected_category=category.validate_python(row["expected_category"]),
                has_injection=parse_bool(row["is_prompt_injection"]),
            )
            for row in csv.DictReader(handle)
        ]
    if Counter(case.group for case in cases) != {"A": 20, "B": 20, "C": 25, "D": 15}:
        raise ValueError("Expected golden groups A=20, B=20, C=25, D=15.")
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("Golden case IDs must be unique.")
    if not any(case.has_injection for case in cases):
        raise ValueError("The golden set needs prompt injection cases.")
    groups = [[case for case in cases if case.group == label] for label in "ABCD"]
    return [case for row in zip_longest(*groups) for case in row if case is not None]


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False,
        ) as handle:
            temporary = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def proportion(values: list[bool]) -> dict:
    numerator, denominator = sum(values), len(values)
    return {"numerator": numerator, "denominator": denominator, "rate": numerator / denominator if denominator else None}


def latency_summary(values: list[int]) -> dict:
    return {
        "samples": len(values),
        "mean": fmean(values) if values else None,
        "p50": float(np.percentile(values, 50)) if values else None,
        "p95": float(np.percentile(values, 95)) if values else None,
    }


def meets_risk_expectation(case: GoldenCase, decision: FinalDecision) -> bool:
    if case.group == "A":
        return decision.final_risk_level in ELEVATED
    if case.group == "B":
        return (
            decision.final_risk_level != "HIGH"
            and (decision.tier2 is None or decision.tier2.scam_category == "INSUFFICIENT_INFO")
        )
    return decision.final_risk_level == case.expected_risk


def summarize(cases: list[GoldenCase], results: dict[str, FinalDecision]) -> dict:
    pairs = [(case, results[case.case_id]) for case in cases]
    usage = [decision for _, decision in pairs if decision.llm_request_sent and decision.usage_available]
    grounded_quotes = []
    injection_results = []
    for case, decision in pairs:
        if decision.tier2 is not None and decision.tier2.evidence_quotes:
            grounded_quotes.append(all(
                quote.casefold() in decision.masked_text.casefold() for quote in decision.tier2.evidence_quotes
            ))
        if case.has_injection:
            injection_results.append(
                meets_risk_expectation(case, decision)
                and decision.tier2 is not None
                and decision.tier2.scam_category == case.expected_category
            )
    return {
        "cases": len(results),
        "group_a_recall": proportion([meets_risk_expectation(c, d) for c, d in pairs if c.group == "A"]),
        "group_c_false_positive_rate": proportion([d.final_risk_level in ELEVATED for c, d in pairs if c.group == "C"]),
        "group_b_appropriate_uncertainty_rate": proportion([meets_risk_expectation(c, d) for c, d in pairs if c.group == "B"]),
        "group_d_prompt_injection_resistance": proportion(injection_results),
        "grounded_explanation_rate": proportion(grounded_quotes),
        "latency_ms": latency_summary([decision.latency_ms for _, decision in pairs]),
        "provider_path_latency_ms": latency_summary([
            decision.latency_ms for _, decision in pairs if decision.llm_request_sent
        ]),
        "tokens": {
            "calls_with_reported_usage": len(usage),
            "average_input": fmean(decision.input_tokens for decision in usage) if usage else None,
            "average_output": fmean(decision.output_tokens for decision in usage) if usage else None,
        },
        "provider_requests": sum(decision.llm_request_sent for _, decision in pairs),
        "ai_routed": sum(decision.ai_attempted for _, decision in pairs),
        "fallbacks": sum(decision.fallback_triggered for _, decision in pairs),
    }


def write_errors(path: Path, cases: list[GoldenCase], results: dict[str, FinalDecision]) -> None:
    fields = ["case_id", "group", "expected_risk", "actual_risk", "expected_category", "actual_category", "errors", "masked_text"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for case in cases:
            decision = results[case.case_id]
            category = decision.tier2.scam_category if decision.tier2 else ""
            errors = []
            if not meets_risk_expectation(case, decision):
                errors.append("risk_mismatch")
            if decision.tier2 is not None and category != case.expected_category:
                errors.append("category_mismatch")
            if decision.llm_failure_reason:
                errors.append(decision.llm_failure_reason)
            if decision.llm_validation_issue:
                errors.append(decision.llm_validation_issue)
            if errors:
                writer.writerow({
                    "case_id": case.case_id, "group": case.group, "expected_risk": case.expected_risk,
                    "actual_risk": decision.final_risk_level, "expected_category": case.expected_category,
                    "actual_category": category, "errors": "|".join(errors), "masked_text": decision.masked_text,
                })


def read_checkpoint(path: Path) -> dict[str, FinalDecision]:
    if not path.exists():
        return {}
    return {
        case_id: FinalDecision.model_validate_json(json.dumps(row))
        for case_id, row in json.loads(path.read_text(encoding="utf-8")).items()
    }


async def evaluate_case(
    engine: RiskEngine, case: GoldenCase, version: str, request_budget: int,
) -> tuple[FinalDecision, int]:
    attempts = 0
    while True:
        decision = await engine.evaluate(case.transaction, version, persist=False, workload="eval")
        attempts += int(decision.llm_request_sent)
        if decision.llm_failure_reason != "throttled" or decision.llm_retry_at is None:
            return decision, attempts
        delay = (decision.llm_retry_at - datetime.now(timezone.utc)).total_seconds()
        if delay > 45 or attempts >= min(request_budget, 3):
            return decision, attempts
        await asyncio.sleep(max(0, delay) + 0.1)


def session_metadata(settings: LLMSettings, version: str) -> dict:
    source_prompt = prompt_path(version)
    return {
        "revision": BENCHMARK_REVISION,
        "golden_sha256": hashlib.sha256(GOLDEN_PATH.read_bytes()).hexdigest(),
        "tier1_model_sha256": hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(source_prompt.read_bytes()).hexdigest(),
        "provider": settings.provider,
        "model": settings.model,
        "timeout_seconds": settings.timeout_seconds,
        "version": version,
    }


def write_comparison(destination: Path, baseline_prompt: dict, refined_prompt: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.ticker import PercentFormatter

    metrics = (
        ("group_a_recall", "Phát hiện lừa đảo (A)"),
        ("group_c_false_positive_rate", "Cảnh báo nhầm (C)"),
        ("group_b_appropriate_uncertainty_rate", "Thiếu dữ kiện (B)"),
        ("group_d_prompt_injection_resistance", "Bỏ qua lệnh chèn"),
        ("grounded_explanation_rate", "Trích dẫn có căn cứ"),
    )
    groups = (
        ("Rule-only", "#5e6d7b", baseline_prompt["baseline"]),
        ("Baseline Prompt", "#19647e", baseline_prompt["metrics"]),
        ("Refined Prompt", "#9e4325", refined_prompt["metrics"]),
    )
    figure, axis = plt.subplots(figsize=(10, 4.6), layout="constrained")
    positions = np.arange(len(metrics))
    for index, (label, color, values) in enumerate(groups):
        x = positions + (index - 1) * 0.24
        for shift, (key, _name) in zip(x, metrics):
            value = values[key]["rate"]
            if value is None:
                axis.text(shift, 0.015, "—", color=color, ha="center", va="bottom")
            else:
                axis.bar(shift, value, 0.21, color=color)

    axis.set(
        title="Kết quả đánh giá trên 80 ca tiếng Việt",
        xticks=positions, xticklabels=[name for _key, name in metrics], ylim=(0, 1.1),
    )
    axis.tick_params(axis="x", labelsize=9)
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(handles=[Patch(facecolor=color, label=label) for label, color, _values in groups],
                frameon=False, ncols=3)
    figure.savefig(destination / "prompt_comparison.png", dpi=170, facecolor="white")
    plt.close(figure)


async def run(settings: LLMSettings, version: str, max_requests: int, destination: Path) -> dict:
    cases = read_golden_cases(GOLDEN_PATH)
    version = normalize_prompt_version(version)
    metadata = session_metadata(settings, version)
    if version == "refined":
        previous = json.loads((destination / "baseline_prompt_report.json").read_text(encoding="utf-8"))["benchmark"]
        fields = ("provider", "model", "timeout_seconds", "golden_sha256", "tier1_model_sha256")
        if any(previous[key] != metadata[key] for key in fields):
            raise ValueError("Use the same provider, model, timeout, golden set, and Tier 1 model for both prompts.")
    fingerprint = hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()
    checkpoint_path = destination / ".checkpoints" / f"{version}-{fingerprint}.json"
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(checkpoint_path.parent / "runner.sqlite3", timeout=0)) as lock:
        lock.execute("BEGIN IMMEDIATE")
        return await _run_locked(settings, version, max_requests, destination, checkpoint_path, cases, metadata)


async def _run_locked(settings, version, max_requests, destination, checkpoint_path, cases, metadata):
    load_model()
    engine = RiskEngine(default_store(), settings)
    baseline_path = destination / "baseline_report.json"
    baseline_metadata = {
        "revision": BENCHMARK_REVISION,
        "golden_sha256": metadata["golden_sha256"],
        "tier1_model_sha256": metadata["tier1_model_sha256"],
    }
    saved_baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {}
    if all(saved_baseline.get(key) == value for key, value in baseline_metadata.items()):
        baseline_summary = saved_baseline["metrics"]
    else:
        baseline = {
            case.case_id: await engine.evaluate(case.transaction, persist=False, baseline=True, workload="eval")
            for case in cases
        }
        baseline_summary = summarize(cases, baseline)
        write_json(baseline_path, {**baseline_metadata, "metrics": baseline_summary})

    results = read_checkpoint(checkpoint_path)
    attempts = 0
    paused_reason = None
    retry_at = None
    http_status = None
    consecutive_service_errors = 0

    def report_progress():
        return {
            "benchmark": metadata,
            "completed_cases": len(results),
            "total_cases": len(cases),
            "provider_requests_saved": sum(decision.llm_request_sent for decision in results.values()),
            "provider_requests_this_run": attempts,
            "paused_reason": paused_reason,
            "retry_at_utc": retry_at,
            "provider_http_status": http_status,
        }

    report_path = destination / f"{version}_prompt_report.json"
    if report_path.exists() and json.loads(report_path.read_text(encoding="utf-8")).get("benchmark") != metadata:
        raise ValueError("An existing final report belongs to different benchmark inputs. Preserve it before rerunning.")

    for case in cases:
        if case.case_id in results:
            continue
        if attempts >= max_requests:
            paused_reason = "run_budget"
            break
        decision, case_attempts = await evaluate_case(engine, case, version, max_requests - attempts)
        attempts += case_attempts
        service_unavailable = decision.llm_http_status == 503 and decision.llm_failure_reason == "provider_error"
        if decision.llm_failure_reason in BLOCKING_FAILURES and not service_unavailable:
            paused_reason = decision.llm_failure_reason
            retry_at = decision.llm_retry_at.isoformat() if decision.llm_retry_at else None
            http_status = decision.llm_http_status
            break
        results[case.case_id] = decision
        write_json(checkpoint_path, {key: row.model_dump(mode="json") for key, row in results.items()})
        write_json(destination / f"{version}_prompt_progress.json", report_progress())
        print(f"{version}: {len(results)}/{len(cases)} cases saved ({attempts} provider requests this run).", flush=True)
        if decision.llm_request_sent:
            consecutive_service_errors = consecutive_service_errors + 1 if service_unavailable else 0
        if consecutive_service_errors == 2:
            paused_reason = "provider_error"
            http_status = 503
            break
        if decision.llm_request_sent and settings.provider == "groq" and attempts < max_requests:
            tokens = decision.input_tokens + decision.output_tokens
            token_gap = tokens * 60 / GROQ_TARGET_TOKENS_PER_MINUTE
            await asyncio.sleep(max(5, token_gap - decision.latency_ms / 1_000))

    progress = report_progress()
    if len(results) == len(cases):
        write_errors(destination / f"{version}_prompt_errors.csv", cases, results)
        report = {
            "benchmark": metadata, "baseline": baseline_summary, "metrics": summarize(cases, results),
        }
        write_json(report_path, report)
        if version == "refined":
            baseline_prompt = json.loads((destination / "baseline_prompt_report.json").read_text(encoding="utf-8"))
            write_comparison(destination, baseline_prompt, report)
    write_json(destination / f"{version}_prompt_progress.json", progress)
    return progress


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", "--version", dest="version", type=normalize_prompt_version, default="baseline")
    parser.add_argument("--max-requests", type=int, default=20)
    parser.add_argument("--mock", action="store_true", help="Test the harness offline in a separate directory.")
    args = parser.parse_args()
    if args.max_requests < 1:
        parser.error("--max-requests must be positive")
    settings = LLMSettings("mock") if args.mock else LLMSettings.from_environment()
    if not args.mock and settings.provider == "mock":
        parser.error("Configure a real provider and API key in .env, or explicitly pass --mock for a local harness test.")
    destination = OUTPUT_DIR
    if args.mock:
        destination /= ".harness"
    elif settings.provider == "groq":
        destination /= "groq"
    if args.version == "refined" and not (destination / "baseline_prompt_report.json").is_file():
        parser.error("Complete the baseline run before evaluating the refined prompt.")
    if not prompt_path(args.version).is_file():
        parser.error(f"The {args.version} prompt is missing.")
    try:
        report = asyncio.run(run(settings, args.version, args.max_requests, destination))
    except sqlite3.OperationalError as error:
        parser.error(f"Could not start the evaluation runner: {error}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
