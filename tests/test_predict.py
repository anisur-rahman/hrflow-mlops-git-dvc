"""Tests for loading a trusted model and predicting one employee."""

from __future__ import annotations

from pathlib import Path

import joblib
import pytest
import yaml

from src.predict import (
    expected_md5_from_lock,
    file_md5,
    load_trusted_model,
    predict_employee,
)
from src.train import train_model

from tests.conftest import FAST_TRAIN_PARAMS

SAMPLE_EMPLOYEE = {
    "age": 26,
    "salary": 52_000,
    "years_experience": 3,
    "department": "Sales",
    "job_satisfaction": 1,
    "work_life_balance": 1,
    "monthly_hours": 210,
    "years_at_company": 1,
}


@pytest.fixture
def saved_model(train_csv: Path, tmp_path: Path) -> Path:
    model, _ = train_model(train_csv, FAST_TRAIN_PARAMS)
    path = tmp_path / "attrition_model.pkl"
    joblib.dump(model, path)
    return path


def test_prediction_output_format(saved_model: Path) -> None:
    model = load_trusted_model(saved_model, expected_md5=file_md5(saved_model))
    result = predict_employee(model, SAMPLE_EMPLOYEE)
    assert result["attrition"] in {"Yes", "No"}
    assert 0.0 <= result["probability_of_leaving"] <= 1.0


def test_unhappy_employee_is_riskier_than_happy_employee(saved_model: Path) -> None:
    model = load_trusted_model(saved_model, expected_md5=file_md5(saved_model))
    happy = {**SAMPLE_EMPLOYEE, "job_satisfaction": 4, "work_life_balance": 4,
             "monthly_hours": 150, "years_at_company": 8, "salary": 90_000}
    unhappy_risk = predict_employee(model, SAMPLE_EMPLOYEE)["probability_of_leaving"]
    happy_risk = predict_employee(model, happy)["probability_of_leaving"]
    assert unhappy_risk > happy_risk


def test_missing_field_is_rejected(saved_model: Path) -> None:
    model = load_trusted_model(saved_model, expected_md5=file_md5(saved_model))
    incomplete = {key: value for key, value in SAMPLE_EMPLOYEE.items() if key != "age"}
    with pytest.raises(ValueError, match="missing fields"):
        predict_employee(model, incomplete)


def test_tampered_model_is_refused(saved_model: Path) -> None:
    trusted_hash = file_md5(saved_model)
    with saved_model.open("ab") as handle:
        handle.write(b"tampered")
    with pytest.raises(ValueError, match="Refusing to load"):
        load_trusted_model(saved_model, expected_md5=trusted_hash)


def test_hash_is_read_from_dvc_lock(saved_model: Path, tmp_path: Path) -> None:
    lock = {"schema": "2.0", "stages": {"train": {"outs": [
        {"path": str(saved_model), "md5": file_md5(saved_model), "size": 1}]}}}
    lock_file = tmp_path / "dvc.lock"
    lock_file.write_text(yaml.safe_dump(lock))
    assert expected_md5_from_lock(saved_model, lock_file) == file_md5(saved_model)
    assert load_trusted_model(saved_model, lock_file) is not None


def test_missing_model_file_gives_helpful_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="dvc pull"):
        load_trusted_model(tmp_path / "nope.pkl", expected_md5="0" * 32)
