"""Shared constants and helpers used by every pipeline stage."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PARAMS_FILE = Path("params.yaml")

ID_COLUMN = "employee_id"
TARGET_COLUMN = "attrition"
CATEGORICAL_FEATURES = ["department"]
NUMERIC_FEATURES = [
    "age",
    "salary",
    "years_experience",
    "job_satisfaction",
    "work_life_balance",
    "monthly_hours",
    "years_at_company",
]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
# Column order as it appears in the CSV file.
REQUIRED_COLUMNS = [
    ID_COLUMN,
    "age",
    "salary",
    "years_experience",
    "department",
    "job_satisfaction",
    "work_life_balance",
    "monthly_hours",
    "years_at_company",
    TARGET_COLUMN,
]
VALID_TARGET_VALUES = {"Yes", "No"}
DEPARTMENTS = ["Engineering", "Finance", "HR", "Marketing", "Operations", "Sales"]


def get_logger(name: str) -> logging.Logger:
    """Return a logger that prints simple, readable messages."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger(name)


def load_params(section: str, params_file: Path = PARAMS_FILE) -> dict[str, Any]:
    """Read one section (for example ``train``) from ``params.yaml``."""
    if not params_file.exists():
        raise FileNotFoundError(f"Parameter file not found: {params_file}")
    with params_file.open(encoding="utf-8") as handle:
        all_params = yaml.safe_load(handle) or {}
    if section not in all_params:
        raise KeyError(f"Section '{section}' is missing from {params_file}")
    return all_params[section]
