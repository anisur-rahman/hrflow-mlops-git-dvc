"""Generate a reproducible, fully synthetic employee dataset.

No real people are represented. Each row is drawn from the same random
number generator in a fixed order, so the first N rows of a larger dataset
are identical to a dataset of N rows generated with the same seed. That
property lets data-v2 (15 rows) extend data-v1 (10 rows), and so on.

Usage:
    python -m src.generate_data --records 10 --output data/raw/employees.csv
    python -m src.generate_data --records 5000 --missing-rate 0.01
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

from src.common import (
    DEPARTMENTS,
    ID_COLUMN,
    NUMERIC_FEATURES,
    REQUIRED_COLUMNS,
    TARGET_COLUMN,
    VALID_TARGET_VALUES,
    get_logger,
)

logger = get_logger("generate_data")

DEFAULT_SEED = 35
DEFAULT_OUTPUT = Path("data/raw/employees.csv")
# Average salary per department, used to make salaries look plausible.
BASE_SALARY = {
    "Engineering": 85_000,
    "Finance": 75_000,
    "HR": 60_000,
    "Marketing": 65_000,
    "Operations": 58_000,
    "Sales": 55_000,
}


def _attrition_probability(row: dict) -> float:
    """Turn employee features into a synthetic probability of leaving.

    Low satisfaction, poor work-life balance, long hours, short tenure and
    a salary below the department average all raise the probability.
    """
    salary_gap = (row["salary"] - BASE_SALARY[row["department"]]) / 10_000
    score = (
        -1.0
        - 0.80 * (row["job_satisfaction"] - 2.5)
        - 0.70 * (row["work_life_balance"] - 2.5)
        + 0.035 * (row["monthly_hours"] - 170)
        - 0.25 * min(row["years_at_company"], 10)
        - 0.25 * salary_gap
        - 0.03 * (row["age"] - 35)
    )
    return 1.0 / (1.0 + math.exp(-score))


def _generate_one_employee(rng: np.random.Generator, number: int) -> dict:
    """Create a single synthetic employee record.

    Every call consumes exactly the same number of random draws, which keeps
    the dataset prefix-stable across different record counts.
    """
    age = int(rng.integers(22, 61))
    department = DEPARTMENTS[int(rng.integers(0, len(DEPARTMENTS)))]
    max_experience = age - 21
    years_experience = int(rng.integers(0, max_experience + 1))
    years_at_company = int(rng.integers(0, years_experience + 1))
    salary_noise = float(rng.normal(0, 6_000))
    job_satisfaction = int(rng.integers(1, 5))
    work_life_balance = int(rng.integers(1, 5))
    monthly_hours = int(rng.integers(140, 221))
    leave_draw = float(rng.random())

    salary = BASE_SALARY[department] + 2_000 * years_experience + salary_noise
    row = {
        ID_COLUMN: f"EMP{number:05d}",
        "age": age,
        "salary": int(round(max(salary, 30_000), -2)),
        "years_experience": years_experience,
        "department": department,
        "job_satisfaction": job_satisfaction,
        "work_life_balance": work_life_balance,
        "monthly_hours": monthly_hours,
        "years_at_company": years_at_company,
    }
    row[TARGET_COLUMN] = "Yes" if leave_draw < _attrition_probability(row) else "No"
    return row


def generate_employees(
    n_records: int, seed: int = DEFAULT_SEED, missing_rate: float = 0.0
) -> pd.DataFrame:
    """Generate ``n_records`` synthetic employees.

    Args:
        n_records: Number of rows to create (must be positive).
        seed: Random seed. The same seed always gives the same data.
        missing_rate: Fraction of numeric feature cells to blank out, used to
            exercise missing-value handling. Identifiers and the target are
            never blanked.
    """
    if n_records <= 0:
        raise ValueError("n_records must be a positive integer")
    if not 0.0 <= missing_rate < 0.5:
        raise ValueError("missing_rate must be between 0.0 and 0.5")

    rng = np.random.default_rng(seed)
    employees = pd.DataFrame(
        [_generate_one_employee(rng, number) for number in range(1, n_records + 1)],
        columns=REQUIRED_COLUMNS,
    )

    if missing_rate > 0:
        # A separate generator so missing values never change the base rows.
        missing_rng = np.random.default_rng(seed + 1)
        mask = missing_rng.random((n_records, len(NUMERIC_FEATURES))) < missing_rate
        # Nullable integers keep values like 26 (not 26.0) next to blanks.
        numeric = employees[NUMERIC_FEATURES].astype("Int64")
        employees[NUMERIC_FEATURES] = numeric.mask(mask)

    return employees


def validate_employees(employees: pd.DataFrame) -> None:
    """Raise ``ValueError`` if the dataset breaks the expected schema."""
    missing_columns = [c for c in REQUIRED_COLUMNS if c not in employees.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    if employees.empty:
        raise ValueError("Dataset contains no records")
    if employees[ID_COLUMN].isna().any() or employees[ID_COLUMN].duplicated().any():
        raise ValueError("employee_id values must be present and unique")
    invalid_targets = set(employees[TARGET_COLUMN].dropna()) - VALID_TARGET_VALUES
    if invalid_targets or employees[TARGET_COLUMN].isna().any():
        raise ValueError(f"attrition must be Yes or No, found: {invalid_targets}")
    for column, low, high in [
        ("age", 18, 70),
        ("job_satisfaction", 1, 4),
        ("work_life_balance", 1, 4),
    ]:
        values = employees[column].dropna()
        if ((values < low) | (values > high)).any():
            raise ValueError(f"{column} must be between {low} and {high}")


def save_employees(employees: pd.DataFrame, output_path: Path) -> None:
    """Write the dataset to CSV, creating the parent folder if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    employees.to_csv(output_path, index=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic HR data")
    parser.add_argument("--records", type=int, required=True, help="Number of rows")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Random seed")
    parser.add_argument("--missing-rate", type=float, default=0.0)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    employees = generate_employees(args.records, args.seed, args.missing_rate)
    validate_employees(employees)
    save_employees(employees, args.output)
    attrition_rate = (employees[TARGET_COLUMN] == "Yes").mean()
    logger.info(
        "Wrote %d records to %s (attrition rate %.1f%%, seed %d)",
        len(employees),
        args.output,
        100 * attrition_rate,
        args.seed,
    )


if __name__ == "__main__":
    main()
