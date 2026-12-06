"""Project paid-standard token cost and mean latency from completed measured runs."""

import argparse
import json
from pathlib import Path

from src.eval.run_eval import write_json
from src.risk_engine.tier1_scorer import PROJECT_ROOT


EDA_PATH = PROJECT_ROOT / "outputs/eda/eda_summary.json"
EVAL_PATH = PROJECT_ROOT / "outputs/eval/historical/refined_prompt_report.json"
OUTPUT_PATH = PROJECT_ROOT / "outputs/eval/historical/unit_economics.json"
TRANSACTIONS = 1_000_000
PRICING = {
    ("gemini", "gemini-3.5-flash-lite"): {
        "source": "https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite",
        "checked_on": "2026-12-04",
        "tier": "Paid standard text",
        "usd_per_million_input_tokens": 0.30,
        "usd_per_million_output_tokens": 2.50,
    },
    ("groq", "openai/gpt-oss-120b"): {
        "source": "https://console.groq.com/docs/models#production-models",
        "checked_on": "2026-12-04",
        "tier": "Developer plan text",
        "usd_per_million_input_tokens": 0.33,
        "usd_per_million_output_tokens": 0.71,
    },
}


def project(eda: dict, refined_report: dict) -> dict:
    benchmark = refined_report["benchmark"]
    if benchmark["version"] != "refined":
        raise ValueError("Use the completed refined-prompt benchmark for unit economics.")
    provider_model = benchmark["provider"], benchmark["model"]
    if provider_model not in PRICING:
        raise ValueError("The measured provider and model must match the verified pricing reference.")
    pricing = {"provider": provider_model[0], "model": provider_model[1], **PRICING[provider_model]}
    metrics = refined_report["metrics"]
    if metrics["cases"] != 80 or not metrics["tokens"]["calls_with_reported_usage"]:
        raise ValueError("Unit economics requires the complete real refined-prompt report with measured token usage.")
    measured_rate = eda["q5_tier1_tradeoff"]["recommended_medium"]["test"]["routing_rate"]
    average_input = metrics["tokens"]["average_input"]
    average_output = metrics["tokens"]["average_output"]
    tier1_latency = refined_report["baseline"]["latency_ms"]["mean"]
    provider_path_latency = metrics["provider_path_latency_ms"]["mean"]
    provider_increment = max(0, provider_path_latency - tier1_latency)
    cost_per_request = (
        average_input * pricing["usd_per_million_input_tokens"]
        + average_output * pricing["usd_per_million_output_tokens"]
    ) / 1_000_000

    def scenario(call_rate: float, use_tier1: bool) -> dict:
        calls = round(TRANSACTIONS * call_rate)
        latency = (tier1_latency if use_tier1 else 0) + call_rate * provider_increment
        return {
            "transactions": TRANSACTIONS, "llm_calls": calls, "routing_rate": call_rate,
            "cost_usd": round(calls * cost_per_request, 2),
            "estimated_mean_latency_ms": round(latency, 2),
        }

    return {
        "pricing_assumption": pricing,
        "scope": "1,000,000 TRANSFER and CASH_OUT transactions, matching PaySim routing scope.",
        "latency_assumption": (
            "Approximates provider overhead by subtracting the measured Tier 1-only mean "
            "from the mean end-to-end provider path. Excludes rate-limit waits."
        ),
        "routing_assumption": "Uses validation-selected MEDIUM on the PaySim temporal test split.",
        "usage_samples": metrics["tokens"]["calls_with_reported_usage"],
        "average_input_tokens": average_input, "average_output_tokens": average_output,
        "all_traffic_to_llm": scenario(1.0, use_tier1=False),
        "two_tier": scenario(measured_rate, use_tier1=True),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eda", type=Path, default=EDA_PATH)
    parser.add_argument("--eval", type=Path, default=EVAL_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    if not args.eval.is_file():
        parser.error("Complete the real refined-prompt benchmark before projecting costs.")
    eda = json.loads(args.eda.read_text(encoding="utf-8"))
    refined_report = json.loads(args.eval.read_text(encoding="utf-8"))
    write_json(args.output, project(eda, refined_report))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
