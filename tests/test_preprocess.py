"""Tests for cleaning and splitting the raw employee data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.common import FEATURE_COLUMNS, ID_COLUMN, TARGET_COLUMN
from src.preprocess import clean_data, load_raw_data, split_data


def test_identifier_is_removed_from_features(raw_employees: pd.DataFrame) -> None:
    cleaned = clean_data(raw_employees)
    assert ID_COLUMN not in cleaned.columns
    assert list(cleaned.columns) == FEATURE_COLUMNS + [TARGET_COLUMN]


def test_target_is_encoded_as_zero_or_one(raw_employees: pd.DataFrame) -> None:
    cleaned = clean_data(raw_employees)
    assert set(cleaned[TARGET_COLUMN].unique()) == {0, 1}
    assert cleaned[TARGET_COLUMN].sum() == (raw_employees[TARGET_COLUMN] == "Yes").sum()


def test_duplicates_and_invalid_targets_are_dropped(raw_employees: pd.DataFrame) -> None:
    dirty = pd.concat([raw_employees, raw_employees.head(3)], ignore_index=True)
    dirty.loc[5, TARGET_COLUMN] = None
    cleaned = clean_data(dirty)
    assert len(cleaned) == len(raw_employees) - 1


def test_missing_feature_values_are_kept_for_imputation(raw_employees: pd.DataFrame) -> None:
    assert clean_data(raw_employees)[FEATURE_COLUMNS].isna().sum().sum() > 0


def test_department_becomes_categorical(raw_employees: pd.DataFrame) -> None:
    assert isinstance(clean_data(raw_employees)["department"].dtype, pd.CategoricalDtype)


def test_split_sizes_and_no_overlap(raw_employees: pd.DataFrame) -> None:
    cleaned = clean_data(raw_employees)
    train, test = split_data(cleaned, test_size=0.25, random_state=42)
    assert len(train) + len(test) == len(cleaned)
    assert len(test) == 100
    assert set(train.index).isdisjoint(test.index)


def test_split_is_stratified(raw_employees: pd.DataFrame) -> None:
    train, test = split_data(clean_data(raw_employees), test_size=0.25, random_state=42)
    assert abs(train[TARGET_COLUMN].mean() - test[TARGET_COLUMN].mean()) < 0.03


def test_split_is_reproducible(raw_employees: pd.DataFrame) -> None:
    cleaned = clean_data(raw_employees)
    first_train, _ = split_data(cleaned, 0.25, 42)
    second_train, _ = split_data(cleaned, 0.25, 42)
    pd.testing.assert_frame_equal(first_train, second_train)


def test_load_raw_data_reports_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="dvc pull"):
        load_raw_data(tmp_path / "missing.csv")


def test_load_raw_data_rejects_wrong_schema(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    pd.DataFrame({"employee_id": ["EMP1"], "age": [30]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="missing columns"):
        load_raw_data(path)
