"""Project model cost and sender latency from recorded benchmark measurements."""

import bisect
import json
from pathlib import Path

from src.eval.fintech_eval import DESTINATION, read_cases
from src.eval.run_eval import write_json
from src.eval.unit_economics import EDA_PATH, TRANSACTIONS


BENCHMARK_PRICING = {
    ("groq", "openai/gpt-oss-120b"): {
        "usd_per_million_input_tokens": 0.33,
        "usd_per_million_output_tokens": 0.71,
        "verified_on": "2026-12-06",
        "source": "https://console.groq.com/docs/models#production-models",
    },
}


def weighted_p95(paths):
    weighted = sorted(
        (value, share / len(samples))
        for samples, share in paths if share > 0 for value in samples
    )
    cumulative = []
    total = 0.0
    for _, weight in weighted:
        total += weight
        cumulative.append(total)
    return weighted[bisect.bisect_left(cumulative, 0.95)][0]


def project(directory=DESTINATION):
    report = json.loads((directory / "eval_report.json").read_text(encoding="utf-8"))
    eda = json.loads(EDA_PATH.read_text(encoding="utf-8"))
    transfers = {
        case.golden.case_id for case in read_cases()
        if case.golden.transaction.mode == "TRANSFER_FLOW"
    }

    def transfer_decisions(configuration):
        stored = json.loads((directory / "runs" / f"{configuration}_checkpoint.json").read_text(encoding="utf-8"))
        return [row for key, row in stored["decisions"].items() if key in transfers]

    rules = [row["elapsed_ms"] for row in transfer_decisions("rule_only")]
    local = [row["elapsed_ms"] for row in transfer_decisions("local_rag")]
    cloud = [row["elapsed_ms"] for row in transfer_decisions("refined_prompt") if row["llm_request_sent"]]
    refined = report["configurations"]["refined_prompt"]
    tokens = refined["metrics"]["tokens"]
    if not all((rules, local, cloud, tokens["calls_with_reported_usage"])):
        raise ValueError("Complete the benchmark before projecting unit economics.")
    pricing = BENCHMARK_PRICING[(refined["benchmark"]["provider"], refined["benchmark"]["model"])]
    unit_price = (tokens["average_input"] * pricing["usd_per_million_input_tokens"]
                  + tokens["average_output"] * pricing["usd_per_million_output_tokens"]) / 1_000_000
    synchronous = eda["q5_tier1_tradeoff"]["recommended_medium"]["test"]["routing_rate"]
    high = report["configurations"]["local_rag"]["metrics"]["high_transfer_eligible_for_enrichment"]
    asynchronous = high["rate"]
    scenarios = []
    for identifier, rate, paths in (
        ("cloud_only", 1.0, [(cloud, 1.0)]),
        ("two_tier", synchronous, [(rules, 1.0 - synchronous), (cloud, synchronous)]),
        ("three_tier", asynchronous, [(local, 1.0)]),
    ):
        calls = round(TRANSACTIONS * rate)
        scenarios.append({
            "id": identifier, "llm_calls": calls, "cost_usd": round(calls * unit_price, 2),
            "estimated_customer_p95_ms": round(weighted_p95(paths), 3),
            "routing_rate": rate,
        })

    return {
        "scenarios": scenarios,
        "scope": "Ước tính cho 1 triệu giao dịch. Phương án ba tầng dùng tỷ lệ ca HIGH đủ điều kiện trên mẫu giả lập. Scam Checker được tính riêng.",
        "latency_basis": "Weighted empirical P95 from measured transfer paths; excludes provider pacing, queue delay and cold starts.",
        "cloud_latency_proxy": "Cloud-only approximated by measured Refined Prompt routed transfer latency including Tier 1.",
        "async_assumption": "One cloud call per eligible HIGH local transfer. Cost excludes infrastructure and analyst staffing.",
        "paySim_medium_routing_rate": synchronous,
        "synthetic_high_transfer_enrichment": high,
        "cloud_usage_samples": tokens["calls_with_reported_usage"],
        "transfer_latency_samples": {"rule": len(rules), "cloud": len(cloud), "local": len(local)},
        "pricing_assumption": pricing,
    }


def chart(result, destination: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = ["Gọi mô hình cho mọi giao dịch", "Hai tầng", "Ba tầng"]
    colors = ["#586D7C", "#35728E", "#087A6A"]
    fig, panels = plt.subplots(1, 2, figsize=(10.8, 4.5), layout="constrained")
    rows = result["scenarios"]
    for ax, field, title in zip(panels, ("cost_usd", "estimated_customer_p95_ms"),
                               ("Chi phí mô hình (USD)", "Thời gian phản hồi P95 (ms)")):
        bars = ax.barh(labels, [r[field] for r in rows], color=colors)
        ax.invert_yaxis()
        ax.bar_label(bars, fmt="%.2f", padding=5)
        ax.margins(x=.22)
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.set_title(title, loc="left")
    fig.suptitle("Chi phí và độ trễ trên một triệu giao dịch")
    fig.savefig(destination, dpi=165, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    result = project()
    write_json(DESTINATION / "unit_economics.json", result)
    chart(result, DESTINATION / "architecture_comparison.png")
