"""Analyze PaySim and evaluate two Tier 1 routing strategies."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from src.risk_engine.tier1_features import MODEL_FEATURES, make_features

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_COLUMNS = ("step", "type", "amount", "nameDest", "isFraud", "isFlaggedFraud")
ELIGIBLE_TYPES = ("TRANSFER", "CASH_OUT")
PERCENTILES = (50, 75, 90, 95, 99)
ROUTING_TARGETS = (0.01, 0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.20)
BLUE = "#19647e"
RED = "#a7233e"


def read_paysim(path: Path, chunksize: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    by_type = []
    eligible = []
    counts = {"true_positive": 0, "false_positive": 0, "false_negative": 0, "true_negative": 0}
    missed_amount = 0.0
    types = {"step": "int16", "amount": "float64", "isFraud": "uint8", "isFlaggedFraud": "uint8"}

    for chunk in pd.read_csv(path, usecols=INPUT_COLUMNS, dtype=types, chunksize=chunksize):
        fraud = chunk["isFraud"].eq(1)
        flagged = chunk["isFlaggedFraud"].eq(1)
        counts["true_positive"] += int((fraud & flagged).sum())
        counts["false_positive"] += int((~fraud & flagged).sum())
        counts["false_negative"] += int((fraud & ~flagged).sum())
        counts["true_negative"] += int((~fraud & ~flagged).sum())
        missed_amount += chunk.loc[fraud & ~flagged, "amount"].sum()
        totals = chunk.assign(fraud_amount=chunk["amount"].where(fraud, 0.0))
        by_type.append(totals.groupby("type").agg(
            transactions=("isFraud", "size"),
            fraud_cases=("isFraud", "sum"),
            fraud_amount=("fraud_amount", "sum"),
        ))
        filtered = chunk.loc[chunk["type"].isin(ELIGIBLE_TYPES), [
            "step", "type", "amount", "nameDest", "isFraud",
        ]].copy()
        filtered["type"] = filtered["type"].astype(pd.CategoricalDtype(ELIGIBLE_TYPES))
        eligible.append(filtered)

    if not by_type:
        raise ValueError("PaySim has no transactions.")
    by_type = pd.concat(by_type).groupby(level=0).sum()
    eligible = pd.concat(eligible, ignore_index=True)
    counts["recall"] = ratio(counts["true_positive"], counts["true_positive"] + counts["false_negative"])
    counts["missed_fraud_amount"] = round(float(missed_amount), 2)
    return by_type, eligible, counts


def ratio(numerator: int, denominator: int) -> float | None:
    return float(numerator / denominator) if denominator else None


def product_summary(by_type: pd.DataFrame, eligible: pd.DataFrame) -> tuple[dict, dict, dict]:
    type_stats = {}
    for name, row in by_type.iterrows():
        total, fraud = int(row["transactions"]), int(row["fraud_cases"])
        type_stats[name] = {
            "transactions": total,
            "fraud_cases": fraud,
            "fraud_rate": ratio(fraud, total),
            "fraud_amount": round(float(row["fraud_amount"]), 2),
        }

    eligible["hour"] = (eligible["step"] % 24).astype("uint8")
    profiles = {}
    for name, group in eligible.groupby("type", observed=True):
        fraud = group["isFraud"].eq(1)
        profiles[name] = {
            "amount_percentiles": {
                label: {
                    f"p{p}": round(float(value), 2) if pd.notna(value) else None
                    for p, value in zip(PERCENTILES, selected.quantile(np.array(PERCENTILES) / 100))
                }
                for label, selected in (
                    ("clean", group.loc[~fraud, "amount"]),
                    ("fraud", group.loc[fraud, "amount"]),
                )
            },
            "by_hour": [],
        }
        for hour, row in group.groupby("hour")["isFraud"].agg(["size", "sum"]).reindex(range(24), fill_value=0).iterrows():
            transactions, fraud_cases = int(row["size"]), int(row["sum"])
            profiles[name]["by_hour"].append({
                "hour": int(hour),
                "transactions": transactions,
                "clean_transactions": transactions - fraud_cases,
                "fraud_cases": fraud_cases,
                "fraud_rate": ratio(fraud_cases, transactions),
            })

    destination_counts = eligible["nameDest"].value_counts()
    destinations_seen_again = destination_counts[destination_counts.gt(1)]
    repeat_rows = eligible["nameDest"].isin(destinations_seen_again.index)
    transfer = eligible["type"].eq("TRANSFER")
    match_columns = ["step", "amount"]
    cash_out_keys = pd.MultiIndex.from_frame(eligible.loc[~transfer, match_columns].drop_duplicates())
    transfer_keys = pd.MultiIndex.from_frame(eligible.loc[transfer, match_columns])
    has_cash_out_match = transfer_keys.isin(cash_out_keys)
    destination_stats = {
        "scope": list(ELIGIBLE_TYPES),
        "unique_destinations": int(len(destination_counts)),
        "repeated_destinations": int(len(destinations_seen_again)),
        "transactions_to_repeated_destinations": int(repeat_rows.sum()),
        "fraud_cases_to_repeated_destinations": int(eligible.loc[repeat_rows, "isFraud"].sum()),
        "max_transactions_at_one_destination": int(destination_counts.max()),
        "transfer_rows_with_same_step_amount_cash_out": int(has_cash_out_match.sum()),
        "fraud_transfer_rows_with_same_step_amount_cash_out": int(
            eligible.loc[transfer, "isFraud"].to_numpy()[has_cash_out_match].sum()
        ),
        "interpretation": (
            "Same-step, same-amount pairs are possible links. The dataset cannot establish their "
            "within-step order or confirm that they belong to the same event."
        ),
    }
    return type_stats, profiles, destination_stats


def routing_metrics(scores: np.ndarray, labels: np.ndarray, threshold: float) -> dict:
    routed = scores >= threshold
    return {
        "threshold": float(threshold),
        "eligible_transactions": int(labels.size),
        "routed_transactions": int(routed.sum()),
        "routing_rate": ratio(int(routed.sum()), labels.size),
        "true_positives": int((routed & labels).sum()),
        "false_positives": int((routed & ~labels).sum()),
        "recall": ratio(int((routed & labels).sum()), int(labels.sum())),
        "false_positive_rate": ratio(int((routed & ~labels).sum()), int((~labels).sum())),
    }


def threshold_curve(validation, test, validation_labels, test_labels) -> list[dict]:
    rows = []
    for target in ROUTING_TARGETS:
        threshold = np.quantile(validation, 1 - target, method="higher")
        rows.append({
            "target_validation_routing_rate": target,
            "validation": routing_metrics(validation, validation_labels, threshold),
            "test": routing_metrics(test, test_labels, threshold),
        })
    return rows


def fit_and_compare(eligible: pd.DataFrame, output: Path) -> dict:
    steps = eligible["step"].to_numpy()
    labels = eligible["isFraud"].to_numpy(dtype=bool)
    amounts = eligible["amount"].to_numpy()
    features = make_features(amounts, eligible["hour"], eligible["type"].eq("CASH_OUT"))
    train_end, validation_end = np.quantile(steps, [0.60, 0.80], method="higher")
    train = steps <= train_end
    validation = (steps > train_end) & (steps <= validation_end)
    test = steps > validation_end
    if any(np.unique(labels[split]).size < 2 for split in (train, validation, test)):
        raise ValueError("Each temporal split must contain both fraud and clean transactions.")

    model = HistGradientBoostingClassifier(
        max_iter=60, max_leaf_nodes=16, min_samples_leaf=100, max_bins=128,
        l2_regularization=1, class_weight="balanced", early_stopping=False, random_state=42,
    )
    with threadpool_limits(limits=4):
        model.fit(features[train], labels[train])
        validation_scores = model.predict_proba(features[validation])[:, 1] * 100
        test_scores = model.predict_proba(features[test])[:, 1] * 100

    validation_labels, test_labels = labels[validation], labels[test]
    model_curve = threshold_curve(validation_scores, test_scores, validation_labels, test_labels)
    rule_curve = threshold_curve(amounts[validation], amounts[test], validation_labels, test_labels)
    medium_candidates = [
        row for row in model_curve
        if 0.05 <= row["validation"]["routing_rate"] <= 0.15
    ]
    if not medium_candidates:
        raise ValueError("No model cutoff met the 5–15% validation routing target.")
    medium = max(medium_candidates, key=lambda row: (
        row["validation"]["recall"], -row["validation"]["routing_rate"],
    ))
    high_candidates = [
        row for row in model_curve
        if 0.01 <= row["validation"]["routing_rate"] <= 0.05
        and row["validation"]["threshold"] > medium["validation"]["threshold"]
    ]
    if not high_candidates:
        raise ValueError("No distinct high-risk cutoff met the 1–5% validation target.")
    high = max(high_candidates, key=lambda row: (
        row["validation"]["recall"], -row["validation"]["routing_rate"],
    ))
    thresholds = {
        "THRESHOLD_MEDIUM": medium["validation"]["threshold"],
        "THRESHOLD_HIGH": high["validation"]["threshold"],
    }
    artifact = {"model": model, "features": MODEL_FEATURES, "thresholds": thresholds}
    joblib.dump(artifact, output / "tier1_model.joblib", compress=3)

    return {
        "scope": list(ELIGIBLE_TYPES),
        "model": type(model).__name__,
        "model_features": list(MODEL_FEATURES),
        "source_features": ["step", "type", "amount"],
        "score_interpretation": "Class-balanced score on a 0–100 scale, not a calibrated fraud probability.",
        "threshold_policy": (
            "Maximize validation recall within 5–15% routed for MEDIUM and 1–5% for HIGH; "
            "break ties by lower routing and report both cutoffs on the untouched test split."
        ),
        "splits": {
            name: {
                "first_step": int(steps[mask].min()),
                "last_step": int(steps[mask].max()),
                "transactions": int(mask.sum()),
                "fraud_cases": int(labels[mask].sum()),
            }
            for name, mask in (("train", train), ("validation", validation), ("test", test))
        },
        "amount_rule_curve": rule_curve,
        "model_curve": model_curve,
        "recommended_thresholds": thresholds,
        "recommended_medium": medium,
        "recommended_high": high,
    }


def save_chart(figure, output: Path, name: str) -> None:
    figure.savefig(output / name, dpi=170, facecolor="white", bbox_inches="tight")
    plt.close(figure)


def write_charts(summary: dict, output: Path) -> None:
    plt.rcParams.update({
        "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
        "font.size": 10, "font.family": "DejaVu Sans",
    })
    transaction_labels = {
        "TRANSFER": "Chuyển tiền", "CASH_OUT": "Rút tiền", "CASH_IN": "Nạp tiền",
        "PAYMENT": "Thanh toán", "DEBIT": "Ghi nợ",
    }
    segments = summary["q1_by_type"]
    types = sorted(segments, key=lambda name: segments[name]["fraud_cases"])
    values = [segments[name]["fraud_cases"] for name in types]
    fig, ax = plt.subplots(figsize=(8.3, 4.4), layout="constrained")
    bars = ax.barh([transaction_labels.get(name, name) for name in types], values, color=BLUE)
    ax.bar_label(bars, labels=[f"{value:,}" for value in values], padding=5)
    fraud_types = [name for name in reversed(types) if segments[name]["fraud_cases"]]
    ax.set(xlabel="Số giao dịch có nhãn gian lận", title="Ca gian lận tập trung ở " + " và ".join(transaction_labels.get(name, name).lower() for name in fraud_types))
    ax.margins(x=0.18)
    save_chart(fig, output, "01_fraud_by_type.png")

    rule = summary["q2_static_rule"]
    fig, ax = plt.subplots(figsize=(8.3, 3.5), layout="constrained")
    values = [rule["true_positive"], rule["false_negative"]]
    bars = ax.barh(["Đánh dấu đúng", "Bỏ sót"], values, color=[BLUE, RED])
    ax.bar_label(bars, labels=[f"{value:,}" for value in values], padding=5)
    missed = f"{1 - rule['recall']:.2%}".replace(".", ",")
    ax.set(xlabel="Số ca gian lận thực tế", title=f"Quy tắc có sẵn bỏ sót {missed} ca gian lận")
    ax.margins(x=0.18)
    save_chart(fig, output, "02_static_rule_gap.png")

    fig, (amount_ax, hour_ax) = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    for name, color in zip(ELIGIBLE_TYPES, [BLUE, RED]):
        profile = summary["q3_amount_and_hour"][name]
        for label, dashes, vietnamese in (("clean", "--", "hợp lệ"), ("fraud", "-", "gian lận")):
            amounts = [profile["amount_percentiles"][label][f"p{p}"] for p in PERCENTILES]
            amount_ax.plot([str(p) for p in PERCENTILES], amounts, dashes, color=color,
                           marker="o", label=f"{transaction_labels[name]} · {vietnamese}")
        hour_ax.plot(range(24), [row["fraud_rate"] for row in profile["by_hour"]], color=color, label=transaction_labels[name])
    amount_ax.set(title="Giao dịch gian lận có số tiền cao ở phân vị 90",
                  xlabel="Phân vị", ylabel="Số tiền (đơn vị PaySim)")
    amount_ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    amount_ax.legend(frameon=False, fontsize=8)
    hour_ax.set(title="Tỷ lệ gian lận cao nhất vào đầu ngày mô phỏng",
                xlabel="Giờ trong ngày mô phỏng", xticks=range(0, 24, 3))
    hour_ax.yaxis.set_major_formatter(PercentFormatter(1))
    hour_ax.legend(frameon=False)
    save_chart(fig, output, "03_amount_and_hour_patterns.png")

    tradeoff = summary["q5_tier1_tradeoff"]
    fig, ax = plt.subplots(figsize=(8.6, 5.0), layout="constrained")
    for key, label, color in (
        ("amount_rule_curve", "Ngưỡng số tiền", BLUE),
        ("model_curve", "Mô hình Tầng 1", RED),
    ):
        rows = [row["test"] for row in tradeoff[key]]
        ax.plot([row["routing_rate"] for row in rows], [row["recall"] for row in rows],
                marker="o", label=label, color=color)
    for name, label in (("recommended_medium", "Ngưỡng cảnh báo"), ("recommended_high", "Ngưỡng rủi ro cao")):
        row = tradeoff[name]["test"]
        ax.annotate(label, (row["routing_rate"], row["recall"]), xytext=(5, 8), textcoords="offset points")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    recall = f"{tradeoff['recommended_medium']['test']['recall']:.2%}".replace(".", ",")
    ax.set(xlabel="Tỷ lệ giao dịch chuyển lên Tầng 2", ylabel="Tỷ lệ phát hiện",
           title=f"Ngưỡng cảnh báo phát hiện {recall} ca gian lận trên tập kiểm thử")
    ax.axvspan(0.05, 0.15, color="#e4eef2", zorder=0, label="Mục tiêu định tuyến 5–15%")
    ax.legend(frameon=False)
    save_chart(fig, output, "04_tier1_tradeoff_curve.png")


def analyze(input_path: Path, output: Path, chunksize: int) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    by_type, eligible, static_rule = read_paysim(input_path, chunksize)
    type_summary, profiles, destinations = product_summary(by_type, eligible)
    tradeoff = fit_and_compare(eligible, output)
    total = int(by_type["transactions"].sum())
    summary = {
        "source": "https://www.kaggle.com/datasets/ealaxi/paysim1",
        "source_file": input_path.name,
        "input_transactions": total,
        "eligible_transactions": len(eligible),
        "eligible_share_of_all_transactions": ratio(len(eligible), total),
        "fraud_cases": int(by_type["fraud_cases"].sum()),
        "amount_unit": "PaySim simulated amount",
        "q1_by_type": type_summary,
        "q2_static_rule": static_rule,
        "q3_amount_and_hour": profiles,
        "q4_destination_behaviors": destinations,
        "q5_tier1_tradeoff": tradeoff,
    }
    write_charts(summary, output)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=PROJECT_ROOT / "data/raw/paysim.csv")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs/eda")
    parser.add_argument("--chunksize", type=int, default=250_000)
    args = parser.parse_args()
    if args.chunksize < 1:
        parser.error("--chunksize must be positive")
    summary = analyze(args.input, args.output_dir, args.chunksize)
    (args.output_dir / "eda_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"Analyzed {summary['input_transactions']:,} transactions; results in {args.output_dir}")


if __name__ == "__main__":
    main()
