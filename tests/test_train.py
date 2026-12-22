"""Tests for model training, serialization and evaluation metrics."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from src.common import FEATURE_COLUMNS
from src.evaluate import compute_metrics
from src.train import build_pipeline, train_model

from tests.conftest import FAST_TRAIN_PARAMS


def test_pipeline_uses_parameters() -> None:
    pipeline = build_pipeline(FAST_TRAIN_PARAMS)
    classifier = pipeline.named_steps["classifier"]
    assert classifier.n_estimators == 20
    assert classifier.max_depth == 4


def test_training_returns_fitted_pipeline_and_cv_metrics(train_csv: Path) -> None:
    model, cv_metrics = train_model(train_csv, FAST_TRAIN_PARAMS)
    assert isinstance(model, Pipeline)
    assert set(cv_metrics) == {"cv_accuracy", "cv_precision", "cv_recall", "cv_f1", "cv_roc_auc"}
    assert all(0.0 <= value <= 1.0 for value in cv_metrics.values())


def test_model_handles_missing_values_and_unknown_department(train_csv: Path) -> None:
    model, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    row = pd.DataFrame([{column: np.nan for column in FEATURE_COLUMNS}])
    row["department"] = "Legal"  # never seen during training
    assert model.predict_proba(row).shape == (1, 2)


def test_training_is_reproducible(train_csv: Path, train_test) -> None:
    test = train_test[1]
    first, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    second, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    # Parallel trees may sum in a different order, so allow float rounding noise.
    np.testing.assert_allclose(
        first.predict_proba(test[FEATURE_COLUMNS]),
        second.predict_proba(test[FEATURE_COLUMNS]),
        atol=1e-12,
    )


def test_model_serialization_round_trip(train_csv: Path, train_test, tmp_path: Path) -> None:
    test = train_test[1]
    model, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    path = tmp_path / "model.pkl"
    joblib.dump(model, path)
    reloaded = joblib.load(path)  # file created by this test, so it is trusted
    np.testing.assert_array_equal(
        model.predict(test[FEATURE_COLUMNS]), reloaded.predict(test[FEATURE_COLUMNS])
    )


def test_metrics_generation(train_csv: Path, train_test) -> None:
    test = train_test[1]
    model, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    metrics = compute_metrics(model, test)
    for name in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
        assert 0.0 <= metrics[name] <= 1.0
    assert sum(metrics["confusion_matrix"].values()) == len(test) == metrics["test_rows"]


def test_model_beats_majority_baseline(train_csv: Path, train_test) -> None:
    """The synthetic target is learnable, so ROC-AUC should exceed chance."""
    model, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    assert compute_metrics(model, train_test[1])["roc_auc"] > 0.6
