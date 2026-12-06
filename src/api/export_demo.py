"""Export only the trained scorer and public evaluation aggregates."""

import json

from src.api.main import evaluation_reports
from src.risk_engine.local_slm_classifier import LocalSLMClassifier
from src.risk_engine.rag_retriever import PatternLibrary, SEED_PATH
from src.risk_engine.tier1_scorer import (
    FREQUENT_ACTIVITY_POINTS, NEW_RECIPIENT_POINTS, PROJECT_ROOT, load_model,
)


def main() -> None:
    report_dir = PROJECT_ROOT / "outputs/eval"
    artifact = load_model()
    model = artifact["model"]
    patterns = PatternLibrary(SEED_PATH)
    local = LocalSLMClassifier(patterns)._active_model(patterns.patterns())
    tfidf, classifier = local.steps[0][1], local.steps[1][1]
    trees = [
        [
            [float(node["value"])] if node["is_leaf"] else [
                int(node["feature_idx"]), float(node["num_threshold"]), int(node["left"]), int(node["right"]),
            ]
            for node in estimators[0].nodes
        ]
        for estimators in model._predictors
    ]
    payload = {
        "patterns": [p.model_dump(mode="json") for p in patterns.patterns()],
        "text_model": {
            "terms": {term: [float(tfidf.idf_[i]), float(classifier.coef_[0][i])]
                      for term, i in tfidf.vocabulary_.items()},
            "intercept": float(classifier.intercept_[0]),
        },
        "model": {
            "baseline": float(model._baseline_prediction.item()), "trees": trees,
            "medium": artifact["thresholds"]["THRESHOLD_MEDIUM"],
            "high": artifact["thresholds"]["THRESHOLD_HIGH"],
            "new_recipient_points": NEW_RECIPIENT_POINTS,
            "recent_activity_points": FREQUENT_ACTIVITY_POINTS,
        },
        "reports": evaluation_reports(report_dir),
    }
    destination = PROJECT_ROOT / "frontend/src/lib/demo-data.json"
    destination.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Exported scorer and aggregate reports to {destination.name}.")


if __name__ == "__main__":
    main()
