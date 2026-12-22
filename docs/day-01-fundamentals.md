# Day 1 — Git and DVC Fundamentals

**Estimated time:** 60–90 minutes
**Verified output:** [`verified-output/day1.log`](verified-output/day1.log)

## 1. Learning objectives

By the end of today you can:

- Create a Python 3.12 virtual environment and install pinned dependencies.
- Initialise a Git repository and a DVC repository inside it.
- Track a dataset with `dvc add` and explain every file it creates.
- Explain the difference between what Git stores and what DVC stores.
- Tag a dataset version (`data-v1`).

## 2. Beginner-friendly explanation

Git is excellent at tracking **small text files** that people edit line by
line: Python code, YAML configuration, Markdown. It keeps every version of
every file forever, inside `.git/`.

Datasets and models are different. They are large, often binary, and change
completely between versions. If you commit a 2 GB CSV to Git ten times, your
repository becomes 20 GB and every `git clone` downloads all of it.

**DVC (Data Version Control)** solves this with a simple trick:

1. It calculates a fingerprint (an **MD5 hash**) of the data file.
2. It moves the real bytes into a **cache** (`.dvc/cache`), named by that hash.
3. It writes a tiny text file (`employees.csv.dvc`) containing the hash.
4. You commit the tiny file to Git.

Git now versions the *pointer*. DVC versions the *data*. Together they give
you a complete, reproducible history.

## 3. Real-world HR example

The HR analytics team receives a monthly export of employee records. In
January there are 10 employees in the pilot dataset. Auditors later ask:
"Which exact data did you use to train the attrition model in January?"
With Git + DVC you answer with one command: `git switch --detach data-v1 &&
dvc checkout`, and the exact January file reappears byte-for-byte.

> All data in this project is **synthetic**. No real employee information is
> used anywhere.

## 4. Workflow diagram

```mermaid
flowchart LR
    csv["employees.csv<br/>(10 rows)"] -- "dvc add" --> hash["MD5 hash<br/>2eec47d1..."]
    hash --> cache[(".dvc/cache/files/md5/2e/ec47d1...")]
    hash --> ptr["employees.csv.dvc"]
    hash --> ign["data/raw/.gitignore<br/>/employees.csv"]
    ptr -- "git add + commit" --> git[(".git history")]
    ign -- "git add + commit" --> git
```

## 5. Exact terminal commands

```bash
# 1. Check tools
git --version
python3.12 --version
code --version   # optional: VS Code CLI

# 2. Go to the project and create the virtual environment
cd ~/codebase/mlops/hrflow-mlops-git-dvc
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
dvc --version

# 3. Initialise Git and DVC
git init -b main
dvc init
git status --short
git add .
git commit -m "Initialize HRFlow Git and DVC project"

# 4. Create dataset version 1 (10 synthetic employees)
python -m src.generate_data --records 10 --output data/raw/employees.csv
cat data/raw/employees.csv
git status --short           # Git sees an untracked data/ folder

# 5. Track the dataset with DVC
dvc add data/raw/employees.csv
cat data/raw/employees.csv.dvc
cat data/raw/.gitignore
find .dvc/cache -type f
git check-ignore -v data/raw/employees.csv

# 6. Commit the pointer, tag the version
git add data/raw/employees.csv.dvc data/raw/.gitignore
git commit -m "Track initial employee dataset (data-v1, 10 records)"
git tag -a data-v1 -m "Dataset v1: 10 synthetic employees"

# 7. Verify
dvc status
git ls-files
git log --oneline --decorate
dvc cache dir
```

## 6. File names and directory locations

| Path | Created by | Tracked by | Purpose |
|---|---|---|---|
| `.git/` | `git init` | — | Git history database |
| `.dvc/config` | `dvc init` | Git | DVC settings (remotes, cache) |
| `.dvc/.gitignore` | `dvc init` | Git | Keeps `.dvc/cache` and `.dvc/tmp` out of Git |
| `.dvc/cache/` | `dvc add` | neither | Content-addressable data store |
| `.dvcignore` | `dvc init` | Git | Paths DVC should ignore |
| `data/raw/employees.csv` | `generate_data.py` | DVC | The real dataset |
| `data/raw/employees.csv.dvc` | `dvc add` | Git | Pointer (hash + size) |
| `data/raw/.gitignore` | `dvc add` | Git | Stops Git from committing the CSV |
| `.gitignore` | you | Git | Ignores `.venv/`, `__pycache__/`, `.env` |

## 7. Complete source code

Files created today (the Python code itself is described in Day 4).

`.gitignore`

```gitignore
# Python
.venv/
__pycache__/
*.pyc
.pytest_cache/

# OS / editor
.DS_Store
.vscode/
.idea/

# Secrets
.env
```

`requirements.txt`

```text
# Pinned versions verified on macOS (Apple Silicon) with Python 3.12.12
dvc==3.67.1
joblib==1.6.0
numpy==2.5.5
pandas==3.1.2
pytest==9.2.0
PyYAML==6.0.5
scikit-learn==1.10.0
```

`src/generate_data.py` — generates the synthetic dataset

```python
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
```

## 8. Expected output

```text
$ dvc init
Initialized DVC repository.

$ cat data/raw/employees.csv.dvc
outs:
- md5: <32 hex characters>
  size: <bytes>
  hash: md5
  path: employees.csv

$ dvc status
Data and pipelines are up to date.
```

Because the generator uses a fixed seed (35), your hash should match the
verified hash below exactly if you use the pinned package versions.

## 9. Actual verified output

```text
$ dvc add data/raw/employees.csv
To track the changes with git, run:
	git add data/raw/.gitignore data/raw/employees.csv.dvc

$ cat data/raw/employees.csv.dvc
outs:
- md5: 2eec47d1bf0878f7e561d1d7ed5ef5b3
  size: 542
  hash: md5
  path: employees.csv

$ cat data/raw/.gitignore
/employees.csv

$ find .dvc/cache -type f
.dvc/cache/files/md5/2e/ec47d1bf0878f7e561d1d7ed5ef5b3

$ git check-ignore -v data/raw/employees.csv
data/raw/.gitignore:1:/employees.csv	data/raw/employees.csv

$ git log --oneline --decorate
0bd5da5 (HEAD -> main, tag: data-v1) Track initial employee dataset (data-v1, 10 records)
71d63b3 Initialize HRFlow Git and DVC project

$ dvc status
Data and pipelines are up to date.
```

Notice the cache path: the first two hash characters (`2e`) become a folder
and the remaining 30 characters become the file name.

The 10 generated records (4 leavers, 6 stayers):

```text
employee_id,age,salary,years_experience,department,job_satisfaction,work_life_balance,monthly_hours,years_at_company,attrition
EMP00001,26,74900,4,HR,1,4,141,2,Yes
EMP00002,25,60500,2,HR,4,3,213,0,No
EMP00003,58,133600,18,Engineering,3,1,210,18,Yes
EMP00004,23,65700,1,Operations,3,1,194,0,Yes
EMP00005,35,57000,1,HR,3,2,191,0,No
EMP00006,59,84700,8,Operations,1,4,151,1,No
EMP00007,53,102600,24,HR,1,4,192,2,No
EMP00008,40,58200,1,Operations,2,4,156,1,No
EMP00009,25,73100,4,Marketing,1,3,183,0,Yes
EMP00010,55,96700,12,Finance,1,1,152,5,No
```

## 10. Common errors and solutions

| Error | Cause | Fix |
|---|---|---|
| `zsh: command not found: dvc` | Virtual environment not active | `source .venv/bin/activate` |
| `ERROR: failed to initiate DVC - .dvc exists` | `dvc init` run twice | Nothing to do; DVC is already initialised |
| `ERROR: ... is not a git repository` on `dvc init` | Ran `dvc init` before `git init` | Run `git init -b main` first (or `dvc init --no-scm` for no Git) |
| `output 'data/raw/employees.csv' is already tracked by SCM` | The CSV was committed to Git before `dvc add` | `git rm -r --cached data/raw/employees.csv`, commit, then `dvc add` |
| `python3.12: command not found` | Python 3.12 not installed | `brew install python@3.12` |

## 11. Git and DVC concepts

- **Git repository** — the `.git/` folder; stores commits, branches and tags.
- **DVC repository** — the `.dvc/` folder inside a Git repo; stores config and cache.
- **DVC metadata file (`.dvc`)** — a YAML pointer with `md5`, `size`, `hash` and `path`.
- **Content hash** — MD5 of the file bytes. Same bytes → same hash, always.
- **Local cache** — `.dvc/cache/files/md5/<2 chars>/<30 chars>`. Files are read-only.
- **Why not commit data to Git?** Git keeps every version forever and every
  clone downloads all of them. Large binary diffs are also useless for review.
  GitHub rejects files over 100 MB.

## 12. Interview questions and answers

1. **Why use Git and DVC together?** Git versions code and small metadata; DVC versions large data and models. The `.dvc` pointer links the two, so one Git commit fully describes code *and* data.
2. **What does `dvc add` do?** Hashes the file, stores it in the cache, writes a `.dvc` pointer and adds the file to `.gitignore`.
3. **Where is the actual data stored?** In the workspace and in `.dvc/cache`. Later, `dvc push` copies it to a remote.
4. **What is a content-addressable cache?** Storage where files are named by the hash of their content, so identical content is stored once.
5. **`git add` vs `dvc add`?** `git add` stages a file for a Git commit. `dvc add` starts tracking data with DVC and produces a pointer that you then `git add`.
6. **Does DVC need the cloud?** No. This project uses only the local filesystem.

## 13. Daily summary to memorize

> "I initialised Git and DVC, generated a reproducible synthetic HR dataset and
> tracked it with `dvc add`. DVC stored the bytes in a content-addressable
> cache and wrote a small `.dvc` pointer containing the MD5 hash. I committed
> the pointer to Git and tagged it `data-v1`, so the repository stays small
> while every dataset version is recoverable."

## 14. Practice exercises

1. Run `python -m src.generate_data --records 10 --output /tmp/check.csv` and
   confirm `md5 -q /tmp/check.csv` prints `2eec47d1bf0878f7e561d1d7ed5ef5b3`.
2. Open `.dvc/cache/files/md5/2e/ec47d1bf0878f7e561d1d7ed5ef5b3` in VS Code.
   It is the same CSV. Try to save an edit — why is it read-only?
3. Run `git ls-files | grep csv`. Why does only the `.dvc` file appear?
4. Run `dvc add data/raw/employees.csv` again without changing the file. What
   happens to the `.dvc` file? (Answer: nothing — same content, same hash.)

## 15. Git commit commands

```bash
git add .
git commit -m "Initialize HRFlow Git and DVC project"

git add data/raw/employees.csv.dvc data/raw/.gitignore
git commit -m "Track initial employee dataset (data-v1, 10 records)"
git tag -a data-v1 -m "Dataset v1: 10 synthetic employees"
```
