"""Predict attrition for one synthetic employee using the saved model.

Joblib/pickle files can execute arbitrary code when loaded, so this script
only loads a model whose MD5 hash matches the hash DVC recorded in
``dvc.lock``. That proves the file was produced by this project's pipeline.

Usage:
    python -m src.predict
    python -m src.predict --age 27 --salary 52000 --job-satisfaction 1
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.pipeline import Pipeline

from src.common import FEATURE_COLUMNS, get_logger

logger = get_logger("predict")

MODEL_PATH = Path("models/attrition_model.pkl")
LOCK_FILE = Path("dvc.lock")


def file_md5(path: Path) -> str:
    """Return the MD5 hash of a file (the same hash DVC uses)."""
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_md5_from_lock(model_path: Path, lock_file: Path) -> str:
    """Find the MD5 that ``dvc.lock`` recorded for the model file."""
    if not lock_file.exists():
        raise FileNotFoundError(f"{lock_file} not found; cannot verify the model")
    lock = yaml.safe_load(lock_file.read_text(encoding="utf-8"))
    for stage in lock.get("stages", {}).values():
        for output in stage.get("outs", []):
            if Path(output["path"]) == model_path:
                return output["md5"]
    raise ValueError(f"{model_path} is not listed as an output in {lock_file}")


def load_trusted_model(
    model_path: Path = MODEL_PATH,
    lock_file: Path = LOCK_FILE,
    expected_md5: str | None = None,
) -> Pipeline:
    """Load the model only after its hash matches the trusted value.

    Args:
        model_path: Model file to load.
        lock_file: ``dvc.lock`` used to look up the trusted hash.
        expected_md5: Trusted hash supplied directly (used by tests). When
            omitted, the hash is read from ``lock_file``.
    """
    if not model_path.exists():
        raise FileNotFoundError(f"{model_path} not found. Run 'dvc pull' or 'dvc repro'.")
    trusted = expected_md5 or expected_md5_from_lock(model_path, lock_file)
    actual = file_md5(model_path)
    if actual != trusted:
        raise ValueError(
            f"Refusing to load {model_path}: hash {actual} does not match trusted "
            f"hash {trusted}. Run 'dvc checkout' to restore the tracked model."
        )
    return joblib.load(model_path)


def predict_employee(model: Pipeline, employee: dict) -> dict:
    """Return the predicted label and probability of leaving."""
    missing = [column for column in FEATURE_COLUMNS if column not in employee]
    if missing:
        raise ValueError(f"Employee record is missing fields: {missing}")
    features = pd.DataFrame([employee])[FEATURE_COLUMNS]
    probability = float(model.predict_proba(features)[0, 1])
    return {
        "attrition": "Yes" if probability >= 0.5 else "No",
        "probability_of_leaving": round(probability, 4),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict attrition for one employee")
    parser.add_argument("--age", type=int, default=26)
    parser.add_argument("--salary", type=int, default=52_000)
    parser.add_argument("--years-experience", type=int, default=3)
    parser.add_argument("--department", default="Sales")
    parser.add_argument("--job-satisfaction", type=int, default=1, choices=[1, 2, 3, 4])
    parser.add_argument("--work-life-balance", type=int, default=1, choices=[1, 2, 3, 4])
    parser.add_argument("--monthly-hours", type=int, default=210)
    parser.add_argument("--years-at-company", type=int, default=1)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    employee = {
        "age": args.age,
        "salary": args.salary,
        "years_experience": args.years_experience,
        "department": args.department,
        "job_satisfaction": args.job_satisfaction,
        "work_life_balance": args.work_life_balance,
        "monthly_hours": args.monthly_hours,
        "years_at_company": args.years_at_company,
    }
    model = load_trusted_model()
    result = predict_employee(model, employee)
    logger.info("Synthetic employee: %s", employee)
    logger.info("Prediction: %s", result)


if __name__ == "__main__":
    main()
