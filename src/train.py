"""Stage 2 - train a Random Forest attrition model.

Input:  data/processed/train.csv, params.yaml (train section)
Output: models/attrition_model.pkl, cv_metrics.json

The saved artifact is a complete scikit-learn ``Pipeline`` (imputation +
one-hot encoding + classifier), so prediction code never has to repeat the
preprocessing steps by hand.

Model selection uses stratified k-fold cross-validation on the *training*
set only (``cv_metrics.json``). The test set is reserved for the final,
independent evaluation in ``evaluate.py``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.common import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    get_logger,
    load_params,
)

logger = get_logger("train")

TRAIN_DATA = Path("data/processed/train.csv")
MODEL_PATH = Path("models/attrition_model.pkl")
CV_METRICS_PATH = Path("cv_metrics.json")


def build_pipeline(params: dict[str, Any]) -> Pipeline:
    """Create the preprocessing + Random Forest pipeline from parameters."""
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        ("encode", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
        ]
    )
    classifier = RandomForestClassifier(
        n_estimators=params["n_estimators"],
        max_depth=params["max_depth"],
        min_samples_split=params["min_samples_split"],
        min_samples_leaf=params.get("min_samples_leaf", 1),
        class_weight=params.get("class_weight"),
        random_state=params["random_state"],
        n_jobs=-1,
    )
    return Pipeline(steps=[("preprocessing", preprocessing), ("classifier", classifier)])


def cross_validate_model(
    model: Pipeline, features: pd.DataFrame, target: pd.Series, folds: int, seed: int
) -> dict[str, float]:
    """Return mean cross-validation scores computed on training data only."""
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    scores = cross_validate(
        model,
        features,
        target,
        cv=splitter,
        scoring=["accuracy", "precision", "recall", "f1", "roc_auc"],
    )
    return {
        f"cv_{name}": round(float(scores[f"test_{name}"].mean()), 4)
        for name in ["accuracy", "precision", "recall", "f1", "roc_auc"]
    }


def train_model(
    train_path: Path, params: dict[str, Any]
) -> tuple[Pipeline, dict[str, float]]:
    """Cross-validate, then fit the final pipeline on all training rows."""
    train = pd.read_csv(train_path)
    features, target = train[FEATURE_COLUMNS], train[TARGET_COLUMN]

    cv_metrics = cross_validate_model(
        build_pipeline(params),
        features,
        target,
        folds=params.get("cv_folds", 5),
        seed=params["random_state"],
    )
    model = build_pipeline(params)
    model.fit(features, target)
    return model, cv_metrics


def main() -> None:
    params = load_params("train")
    logger.info("Training with parameters: %s", params)
    model, cv_metrics = train_model(TRAIN_DATA, params)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    CV_METRICS_PATH.write_text(json.dumps(cv_metrics, indent=2) + "\n", encoding="utf-8")
    logger.info("Saved model to %s", MODEL_PATH)
    logger.info("Cross-validation metrics: %s", cv_metrics)


if __name__ == "__main__":
    main()
