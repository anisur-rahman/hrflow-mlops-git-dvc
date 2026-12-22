"""Tests for synthetic data generation and dataset schema validation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.common import ID_COLUMN, NUMERIC_FEATURES, REQUIRED_COLUMNS, TARGET_COLUMN
from src.generate_data import generate_employees, save_employees, validate_employees

RAW_DATA = Path("data/raw/employees.csv")


def test_generated_data_has_required_columns_in_order() -> None:
    employees = generate_employees(25)
    assert list(employees.columns) == REQUIRED_COLUMNS


@pytest.mark.parametrize("n_records", [10, 15, 20, 500])
def test_generates_requested_number_of_records(n_records: int) -> None:
    assert len(generate_employees(n_records)) == n_records


def test_employee_ids_are_unique() -> None:
    employees = generate_employees(1000)
    assert employees[ID_COLUMN].is_unique


def test_attrition_values_are_yes_or_no() -> None:
    employees = generate_employees(1000)
    assert set(employees[TARGET_COLUMN]) == {"Yes", "No"}


def test_same_seed_gives_identical_data() -> None:
    pd.testing.assert_frame_equal(generate_employees(200, seed=11), generate_employees(200, seed=11))


def test_different_seed_gives_different_data() -> None:
    assert not generate_employees(200, seed=11).equals(generate_employees(200, seed=12))


def test_smaller_dataset_is_prefix_of_larger_dataset() -> None:
    """data-v1 (10 rows) must be the first 10 rows of data-v2 and data-v3."""
    small = generate_employees(10)
    large = generate_employees(20)
    pd.testing.assert_frame_equal(small, large.head(10))


def test_missing_rate_only_affects_numeric_features() -> None:
    employees = generate_employees(2000, missing_rate=0.05)
    assert employees[NUMERIC_FEATURES].isna().sum().sum() > 0
    assert employees[[ID_COLUMN, "department", TARGET_COLUMN]].notna().all().all()
    validate_employees(employees)


def test_years_are_logically_consistent() -> None:
    employees = generate_employees(1000)
    assert (employees["years_at_company"] <= employees["years_experience"]).all()
    assert (employees["years_experience"] <= employees["age"] - 21).all()


@pytest.mark.parametrize("bad_value", [0, -5])
def test_invalid_record_count_is_rejected(bad_value: int) -> None:
    with pytest.raises(ValueError):
        generate_employees(bad_value)


def test_validation_rejects_missing_column() -> None:
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_employees(generate_employees(10).drop(columns=["salary"]))


def test_validation_rejects_duplicate_ids() -> None:
    employees = generate_employees(10)
    employees.loc[1, ID_COLUMN] = employees.loc[0, ID_COLUMN]
    with pytest.raises(ValueError, match="unique"):
        validate_employees(employees)


def test_validation_rejects_invalid_attrition() -> None:
    employees = generate_employees(10)
    employees.loc[0, TARGET_COLUMN] = "Maybe"
    with pytest.raises(ValueError, match="attrition"):
        validate_employees(employees)


def test_save_round_trip(tmp_path: Path) -> None:
    employees = generate_employees(15)
    output = tmp_path / "nested" / "employees.csv"
    save_employees(employees, output)
    pd.testing.assert_frame_equal(pd.read_csv(output), employees)


@pytest.mark.skipif(not RAW_DATA.exists(), reason="Run 'dvc pull' to get the raw dataset")
def test_tracked_raw_dataset_matches_schema() -> None:
    """The DVC-tracked dataset in the workspace passes validation."""
    validate_employees(pd.read_csv(RAW_DATA))
