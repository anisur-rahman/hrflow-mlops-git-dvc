"""Stage 3 - evaluate the trained model on the held-out test set.

Input:  data/processed/test.csv, models/attrition_model.pkl
Output: metrics.json
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from src.common import FEATURE_COLUMNS, TARGET_COLUMN, get_logger

logger = get_logger("evaluate")

TEST_DATA = Path("data/processed/test.csv")
MODEL_PATH = Path("models/attrition_model.pkl")
METRICS_PATH = Path("metrics.json")


def compute_metrics(model: Pipeline, test: pd.DataFrame) -> dict:
    """Calculate classification metrics for the positive class (attrition)."""
    features, target = test[FEATURE_COLUMNS], test[TARGET_COLUMN]
    predicted = model.predict(features)
    probability = model.predict_proba(features)[:, 1]
    tn, fp, fn, tp = confusion_matrix(target, predicted, labels=[0, 1]).ravel()

    has_both_classes = target.nunique() == 2
    return {
        "accuracy": round(float(accuracy_score(target, predicted)), 4),
        "precision": round(float(precision_score(target, predicted, zero_division=0)), 4),
        "recall": round(float(recall_score(target, predicted, zero_division=0)), 4),
        "f1": round(float(f1_score(target, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(target, probability)), 4)
        if has_both_classes
        else None,
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
        "test_rows": int(len(test)),
    }


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} not found. Run 'dvc repro' first.")
    # The model was produced by the previous stage of this same pipeline.
    model = joblib.load(MODEL_PATH)
    metrics = compute_metrics(model, pd.read_csv(TEST_DATA))
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    logger.info("Test metrics: %s", metrics)


if __name__ == "__main__":
    main()
