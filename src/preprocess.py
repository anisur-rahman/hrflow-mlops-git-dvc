"""Stage 1 - clean the raw employee data and split it into train and test sets.

Input:  data/raw/employees.csv
Output: data/processed/train.csv, data/processed/test.csv

Only steps that cannot leak information from the test set happen here
(schema checks, de-duplication, dropping identifiers, encoding the target).
Imputing missing values and one-hot encoding are *learned* transformations,
so they live inside the scikit-learn pipeline in ``train.py`` and are fitted
on the training rows only.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from src.common import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    ID_COLUMN,
    NUMERIC_FEATURES,
    REQUIRED_COLUMNS,
    TARGET_COLUMN,
    VALID_TARGET_VALUES,
    get_logger,
    load_params,
)

logger = get_logger("preprocess")

RAW_DATA = Path("data/raw/employees.csv")
PROCESSED_DIR = Path("data/processed")


def load_raw_data(path: Path) -> pd.DataFrame:
    """Load the raw CSV and confirm every required column exists."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run 'dvc pull' or 'dvc checkout' to restore it."
        )
    employees = pd.read_csv(path)
    missing_columns = [c for c in REQUIRED_COLUMNS if c not in employees.columns]
    if missing_columns:
        raise ValueError(f"Raw data is missing columns: {missing_columns}")
    return employees


def clean_data(employees: pd.DataFrame) -> pd.DataFrame:
    """Remove unusable rows and prepare columns for modelling.

    - Drops duplicate employees (keeps the first occurrence).
    - Drops rows whose target is missing or not Yes/No.
    - Removes the employee identifier, which must never be a model feature.
    - Encodes the target as 1 (Yes, left) and 0 (No, stayed).
    - Normalises department text and stores it as a categorical column.
    Missing *feature* values are kept and imputed later inside the model.
    """
    cleaned = employees.drop_duplicates(subset=ID_COLUMN, keep="first").copy()
    duplicates = len(employees) - len(cleaned)

    valid_target = cleaned[TARGET_COLUMN].isin(VALID_TARGET_VALUES)
    invalid_rows = int((~valid_target).sum())
    cleaned = cleaned[valid_target]

    cleaned[TARGET_COLUMN] = (cleaned[TARGET_COLUMN] == "Yes").astype(int)
    for column in NUMERIC_FEATURES:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    for column in CATEGORICAL_FEATURES:
        cleaned[column] = cleaned[column].str.strip().astype("category")

    logger.info(
        "Removed %d duplicate rows and %d rows with an invalid target; "
        "%d missing feature values left for the model to impute",
        duplicates,
        invalid_rows,
        int(cleaned[FEATURE_COLUMNS].isna().sum().sum()),
    )
    return cleaned[FEATURE_COLUMNS + [TARGET_COLUMN]].reset_index(drop=True)


def split_data(
    cleaned: pd.DataFrame, test_size: float, random_state: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split into train/test sets, stratified by the target when possible."""
    class_counts = cleaned[TARGET_COLUMN].value_counts()
    can_stratify = len(class_counts) == 2 and class_counts.min() >= 2
    return train_test_split(
        cleaned,
        test_size=test_size,
        random_state=random_state,
        stratify=cleaned[TARGET_COLUMN] if can_stratify else None,
    )


def main() -> None:
    params = load_params("preprocess")
    employees = load_raw_data(RAW_DATA)
    cleaned = clean_data(employees)
    train, test = split_data(cleaned, params["test_size"], params["random_state"])

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    train.to_csv(PROCESSED_DIR / "train.csv", index=False)
    test.to_csv(PROCESSED_DIR / "test.csv", index=False)
    logger.info(
        "Training rows: %d, testing rows: %d (attrition rate train %.1f%%, test %.1f%%)",
        len(train),
        len(test),
        100 * train[TARGET_COLUMN].mean(),
        100 * test[TARGET_COLUMN].mean(),
    )


if __name__ == "__main__":
    main()
