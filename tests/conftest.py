"""Shared Pytest fixtures. Tests use temporary folders, never the real data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.generate_data import generate_employees
from src.preprocess import clean_data, split_data

FAST_TRAIN_PARAMS = {
    "n_estimators": 20,
    "max_depth": 4,
    "min_samples_split": 2,
    "min_samples_leaf": 1,
    "class_weight": None,
    "cv_folds": 3,
    "random_state": 42,
}


@pytest.fixture
def raw_employees() -> pd.DataFrame:
    """A 400-row synthetic dataset with a few missing values."""
    return generate_employees(400, seed=7, missing_rate=0.02)


@pytest.fixture
def train_test(raw_employees: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    return split_data(clean_data(raw_employees), test_size=0.25, random_state=42)


@pytest.fixture
def train_csv(tmp_path: Path, train_test) -> Path:
    path = tmp_path / "train.csv"
    train_test[0].to_csv(path, index=False)
    return path
