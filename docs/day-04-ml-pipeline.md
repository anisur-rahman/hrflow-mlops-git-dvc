# Day 4 — Reproducible ML Pipeline

**Estimated time:** 2 hours
**Verified output:** [`verified-output/day4.log`](verified-output/day4.log)

## 1. Learning objectives

- Generate `data-v4` (5,000 synthetic employees with 1% missing values).
- Build a three-stage pipeline with `dvc stage add`.
- Run it with `dvc repro` and read the generated `dvc.lock`.
- Prove **incremental execution**: change one training parameter and watch
  preprocessing get skipped.
- Use `dvc dag`, `dvc status`, `dvc metrics show` and `dvc repro --force`.
- Explain `dvc.yaml` versus `dvc.lock`.

## 2. Beginner-friendly explanation

A **pipeline** is a recipe: "to make `train.csv`, run `preprocess.py` on
`employees.csv` with these parameters". DVC stores the recipe in
`dvc.yaml`. Each stage declares:

- `cmd` — the command to run
- `deps` — files it reads (code and data)
- `params` — keys from `params.yaml` it uses
- `outs` — files it produces (cached by DVC)
- `metrics` — small JSON results (kept in Git with `cache: false`)

When you run `dvc repro`, DVC hashes every dependency and compares it with
the hashes saved in **`dvc.lock`** from the last run. A stage only runs if
something it depends on changed. That's like `make`, but for data science.

| | `dvc.yaml` | `dvc.lock` |
|---|---|---|
| Written by | You (or `dvc stage add`) | DVC, after each run |
| Contains | Commands, dependency *names* | Exact MD5 of every dep, param value and output |
| Purpose | *What* to run | *What happened* last time |
| Commit to Git? | Yes | Yes |

## 3. Real-world HR example

The HR team asks for a retrained model after tweaking the number of trees.
Preprocessing 5,000 rows takes a second here, but on 5 million rows it could
take an hour. DVC sees that only `params.yaml: train` changed and reruns
training and evaluation only — saving the hour.

## 4. Workflow diagram

```mermaid
flowchart TD
    raw["data/raw/employees.csv<br/>md5 57e948be..."] --> pre["preprocess"]
    pp["preprocess.test_size<br/>preprocess.random_state"] -.-> pre
    pre --> tr["train.csv (4,000 rows)"] & te["test.csv (1,000 rows)"]
    tr --> train["train"]
    tp["params.yaml: train"] -.-> train
    train --> model["attrition_model.pkl"] & cv["cv_metrics.json"]
    te --> ev["evaluate"]
    model --> ev
    ev --> met["metrics.json"]
```

**Leakage prevention:** the split happens *before* any learned
transformation. Median imputation and one-hot encoding live inside the
scikit-learn `Pipeline` and are fitted on training rows only. The employee ID
is dropped so the model cannot memorise individuals.

## 5. Exact terminal commands

```bash
source .venv/bin/activate

# data-v4
python -m src.generate_data --records 5000 --missing-rate 0.01 --output data/raw/employees.csv
dvc add data/raw/employees.csv
git add data/raw/employees.csv.dvc
git commit -m "Expand employee dataset to 5,000 records (data-v4)"
git tag -a data-v4 -m "Dataset v4: 5,000 synthetic employees with 1% missing values"
dvc push

# Define the pipeline
dvc stage add -n preprocess \
  -p preprocess.test_size,preprocess.random_state \
  -d src/preprocess.py -d src/common.py -d data/raw/employees.csv \
  -o data/processed/train.csv -o data/processed/test.csv \
  python -m src.preprocess

dvc stage add -n train \
  -p train \
  -d src/train.py -d src/common.py -d data/processed/train.csv \
  -o models/attrition_model.pkl \
  -M cv_metrics.json \
  python -m src.train

dvc stage add -n evaluate \
  -d src/evaluate.py -d src/common.py \
  -d data/processed/test.csv -d models/attrition_model.pkl \
  -M metrics.json \
  python -m src.evaluate

cat dvc.yaml
dvc dag
dvc repro
cat dvc.lock
dvc metrics show
dvc status
dvc repro                # nothing to do

# Incremental execution
sed -i '' 's/n_estimators: 100/n_estimators: 150/' params.yaml
dvc status               # only 'train' changed
dvc repro                # preprocess skipped
dvc params diff
git restore params.yaml
dvc repro                # restored from run-cache, no retraining

# Force all stages
dvc repro --force

# Save the baseline model
git add dvc.yaml dvc.lock metrics.json cv_metrics.json data/processed/.gitignore models/.gitignore
git commit -m "Add reproducible DVC pipeline with baseline model"
git tag -a model-v1 -m "Baseline Random Forest: 100 trees, depth 5"
dvc push
python -m src.predict
```

The raw dataset is tracked by `employees.csv.dvc` and appears only as a
**dependency** in `dvc.yaml`, never as an output — a file can have only one owner.

## 6. File names and directory locations

| Path | Owner | In Git? |
|---|---|---|
| `dvc.yaml` | you | yes |
| `dvc.lock` | DVC | yes |
| `params.yaml` | you | yes |
| `data/processed/train.csv`, `test.csv` | `preprocess` stage | no (DVC cache) |
| `models/attrition_model.pkl` | `train` stage | no (DVC cache) |
| `cv_metrics.json` | `train` stage | yes (`cache: false`) |
| `metrics.json` | `evaluate` stage | yes (`cache: false`) |
| `data/processed/.gitignore`, `models/.gitignore` | DVC | yes |

## 7. Complete source code

### `params.yaml` (baseline, as committed at `model-v1`)

```yaml
preprocess:
  test_size: 0.2
  random_state: 42

train:
  n_estimators: 100
  max_depth: 5
  min_samples_split: 2
  min_samples_leaf: 1
  class_weight: null
  cv_folds: 5
  random_state: 42
```

### `dvc.yaml` (generated by the three `dvc stage add` commands)

```yaml
stages:
  preprocess:
    cmd: python -m src.preprocess
    deps:
    - data/raw/employees.csv
    - src/common.py
    - src/preprocess.py
    params:
    - preprocess.random_state
    - preprocess.test_size
    outs:
    - data/processed/test.csv
    - data/processed/train.csv
  train:
    cmd: python -m src.train
    deps:
    - data/processed/train.csv
    - src/common.py
    - src/train.py
    params:
    - train
    outs:
    - models/attrition_model.pkl
    metrics:
    - cv_metrics.json:
        cache: false
  evaluate:
    cmd: python -m src.evaluate
    deps:
    - data/processed/test.csv
    - models/attrition_model.pkl
    - src/common.py
    - src/evaluate.py
    metrics:
    - metrics.json:
        cache: false
```

### `src/common.py`

```python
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
```

### `src/preprocess.py`

```python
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
```

### `src/train.py`

```python
"""Stage 2 - train a Random Forest attrition model.

Input:  data/processed/train.csv, params.yaml (train section)
Output: models/attrition_model.pkl, cv_metrics.json

The saved artifact is a complete scikit-learn ``Pipeline`` (imputation +
one-hot encoding + classifier), so prediction code never has to repeat the
preprocessing steps by hand.

Model selection uses stratified k-fold cross-validation on the *training*
set only (``cv_metrics.json``). The test set is reserved for the final,
independent evaluation in ``evaluate.py``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.common import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    get_logger,
    load_params,
)

logger = get_logger("train")

TRAIN_DATA = Path("data/processed/train.csv")
MODEL_PATH = Path("models/attrition_model.pkl")
CV_METRICS_PATH = Path("cv_metrics.json")


def build_pipeline(params: dict[str, Any]) -> Pipeline:
    """Create the preprocessing + Random Forest pipeline from parameters."""
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        ("encode", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
        ]
    )
    classifier = RandomForestClassifier(
        n_estimators=params["n_estimators"],
        max_depth=params["max_depth"],
        min_samples_split=params["min_samples_split"],
        min_samples_leaf=params.get("min_samples_leaf", 1),
        class_weight=params.get("class_weight"),
        random_state=params["random_state"],
        n_jobs=-1,
    )
    return Pipeline(steps=[("preprocessing", preprocessing), ("classifier", classifier)])


def cross_validate_model(
    model: Pipeline, features: pd.DataFrame, target: pd.Series, folds: int, seed: int
) -> dict[str, float]:
    """Return mean cross-validation scores computed on training data only."""
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    scores = cross_validate(
        model,
        features,
        target,
        cv=splitter,
        scoring=["accuracy", "precision", "recall", "f1", "roc_auc"],
    )
    return {
        f"cv_{name}": round(float(scores[f"test_{name}"].mean()), 4)
        for name in ["accuracy", "precision", "recall", "f1", "roc_auc"]
    }


def train_model(
    train_path: Path, params: dict[str, Any]
) -> tuple[Pipeline, dict[str, float]]:
    """Cross-validate, then fit the final pipeline on all training rows."""
    train = pd.read_csv(train_path)
    features, target = train[FEATURE_COLUMNS], train[TARGET_COLUMN]

    cv_metrics = cross_validate_model(
        build_pipeline(params),
        features,
        target,
        folds=params.get("cv_folds", 5),
        seed=params["random_state"],
    )
    model = build_pipeline(params)
    model.fit(features, target)
    return model, cv_metrics


def main() -> None:
    params = load_params("train")
    logger.info("Training with parameters: %s", params)
    model, cv_metrics = train_model(TRAIN_DATA, params)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    CV_METRICS_PATH.write_text(json.dumps(cv_metrics, indent=2) + "\n", encoding="utf-8")
    logger.info("Saved model to %s", MODEL_PATH)
    logger.info("Cross-validation metrics: %s", cv_metrics)


if __name__ == "__main__":
    main()
```

### `src/evaluate.py`

```python
"""Stage 3 - evaluate the trained model on the held-out test set.

Input:  data/processed/test.csv, models/attrition_model.pkl
Output: metrics.json
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from src.common import FEATURE_COLUMNS, TARGET_COLUMN, get_logger

logger = get_logger("evaluate")

TEST_DATA = Path("data/processed/test.csv")
MODEL_PATH = Path("models/attrition_model.pkl")
METRICS_PATH = Path("metrics.json")


def compute_metrics(model: Pipeline, test: pd.DataFrame) -> dict:
    """Calculate classification metrics for the positive class (attrition)."""
    features, target = test[FEATURE_COLUMNS], test[TARGET_COLUMN]
    predicted = model.predict(features)
    probability = model.predict_proba(features)[:, 1]
    tn, fp, fn, tp = confusion_matrix(target, predicted, labels=[0, 1]).ravel()

    has_both_classes = target.nunique() == 2
    return {
        "accuracy": round(float(accuracy_score(target, predicted)), 4),
        "precision": round(float(precision_score(target, predicted, zero_division=0)), 4),
        "recall": round(float(recall_score(target, predicted, zero_division=0)), 4),
        "f1": round(float(f1_score(target, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(target, probability)), 4)
        if has_both_classes
        else None,
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
        "test_rows": int(len(test)),
    }


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} not found. Run 'dvc repro' first.")
    # The model was produced by the previous stage of this same pipeline.
    model = joblib.load(MODEL_PATH)
    metrics = compute_metrics(model, pd.read_csv(TEST_DATA))
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    logger.info("Test metrics: %s", metrics)


if __name__ == "__main__":
    main()
```

### `src/predict.py`

```python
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
```

## 8. Expected output

- First `dvc repro`: all three stages run, `Generating lock file 'dvc.lock'`.
- Second `dvc repro`: every stage reports `didn't change, skipping`.
- After changing `n_estimators`: `Stage 'preprocess' didn't change, skipping`,
  then `Running stage 'train'`.

## 9. Actual verified output

```text
$ dvc dag
+----------------------------+
| data/raw/employees.csv.dvc |
+----------------------------+
               *
        +------------+
        | preprocess |
        +------------+
         **         **
+-------+             *
| train |           **
+-------+         *
         **     **
         +----------+
         | evaluate |
         +----------+

$ dvc repro          # first run on data-v4
Running stage 'preprocess':
> python -m src.preprocess
preprocess | Removed 0 duplicate rows and 0 rows with an invalid target; 342 missing feature values left for the model to impute
preprocess | Training rows: 4000, testing rows: 1000 (attrition rate train 19.2%, test 19.2%)
Running stage 'train':
> python -m src.train
train | Cross-validation metrics: {'cv_accuracy': 0.8285, 'cv_precision': 0.8411, 'cv_recall': 0.1351, 'cv_f1': 0.2324, 'cv_roc_auc': 0.8403}
Running stage 'evaluate':
> python -m src.evaluate
evaluate | Test metrics: {'accuracy': 0.821, 'precision': 0.76, 'recall': 0.099, 'f1': 0.1751, 'roc_auc': 0.8204, ...}

$ dvc repro          # again
Stage 'preprocess' didn't change, skipping
Stage 'train' didn't change, skipping
Stage 'evaluate' didn't change, skipping
Data and pipelines are up to date.

# ---- Incremental execution ----
$ dvc status
train:
	changed deps:
		params.yaml:
			modified:           train

$ dvc repro
Stage 'preprocess' didn't change, skipping
Running stage 'train':
train | Training with parameters: {'n_estimators': 150, 'max_depth': 5, ...}
Running stage 'evaluate':

$ dvc params diff
Path         Param               HEAD    workspace
params.yaml  train.n_estimators  100     150

# ---- Revert: DVC's run-cache restores the old outputs ----
$ git restore params.yaml && dvc repro
Stage 'preprocess' didn't change, skipping
Stage 'train' is cached - skipping run, checking out outputs
Stage 'evaluate' is cached - skipping run, checking out outputs
```

**Baseline (`model-v1`) metrics — verified:**

| Metric | Cross-validation (train set) | Test set (1,000 rows) |
|---|---:|---:|
| Accuracy | 0.8285 | 0.8210 |
| Precision | 0.8411 | 0.7600 |
| Recall | 0.1351 | 0.0990 |
| F1 | 0.2324 | 0.1751 |
| ROC-AUC | 0.8403 | 0.8204 |

Accuracy looks good but recall is only 9.9%: the model finds very few
leavers. With ~19% attrition, predicting "No" for everyone already scores
81% accuracy. That's why later days optimise **F1**, not accuracy.

> **Honesty note:** the first `data-v4` attempt wrote integers as `26.0`
> when missing values were present. Because it had not been shared yet, the
> commit was redone after fixing the generator (commit `4e5a259`). The orphan
> cache object from that attempt is visible in Day 7's `dvc gc --dry` output.

## 10. Common errors and solutions

| Error | Cause | Fix |
|---|---|---|
| `output 'data/raw/employees.csv' is already specified in stage: 'data/raw/employees.csv.dvc'` | Declared the raw file as a stage output | Keep it as a `-d` dependency only |
| `ModuleNotFoundError: No module named 'src'` | Ran `python src/train.py` | Use `python -m src.train` from the project root |
| `ERROR: failed to reproduce 'train': output ... does not exist` | Script wrote to a different path than `-o` | Make paths in code and `dvc.yaml` match |
| Stage reruns every time | Output is nondeterministic or a dependency changes on each run | Fix random seeds; don't write timestamps into outputs |
| `Stage 'X' is cached - skipping run` | Not an error: DVC found this exact run in its run-cache | Use `dvc repro --force` to really rerun |

## 11. Git and DVC concepts

- **Stage** — one step with `cmd`, `deps`, `params`, `outs`, `metrics`.
- **DAG** — directed acyclic graph of stages, built from matching outs → deps.
- **`dvc repro`** — runs only stages whose dependencies changed (in DAG order).
- **Run-cache** — DVC remembers outputs for every past (deps, params, cmd) combination and can restore them instantly.
- **`--force`** — ignore the lock and rerun everything.
- **Metrics with `cache: false`** — small JSON kept in Git so `dvc metrics diff` works between commits.

## 12. Interview questions and answers

1. **`dvc.yaml` vs `dvc.lock`?** `dvc.yaml` is the recipe you write; `dvc.lock` records the exact hashes of inputs, params and outputs from the last run.
2. **How does DVC decide what to rerun?** It compares current hashes of deps and param values with `dvc.lock`.
3. **Why commit `dvc.lock`?** It pins the exact data and model versions to the Git commit, enabling `dvc checkout` and reproducibility.
4. **How did you prevent data leakage?** Split first; imputation and encoding are fitted inside the scikit-learn pipeline on training rows only; IDs are dropped.
5. **What is the run-cache?** A store of past stage executions keyed by their inputs, so reverting a change restores outputs without recomputing.

## 13. Daily summary to memorize

> "I defined preprocess, train and evaluate stages with `dvc stage add`.
> `dvc repro` ran them and wrote `dvc.lock` with the MD5 of every input,
> parameter and output. When I changed only `n_estimators`, DVC skipped
> preprocessing and reran training; when I reverted it, DVC restored the old
> model from its run-cache without retraining."

## 14. Practice exercises

1. Change `preprocess.test_size` to `0.25`. Which stages does `dvc status` flag? Revert it.
2. Add a comment line to `src/evaluate.py`. Which stages rerun? Why?
3. Run `dvc dag --md` and paste it into a Markdown preview.
4. Delete `models/attrition_model.pkl`, then run `dvc checkout`. Is training repeated?

## 15. Git commit commands

```bash
git add data/raw/employees.csv.dvc
git commit -m "Expand employee dataset to 5,000 records (data-v4)"
git tag -a data-v4 -m "Dataset v4: 5,000 synthetic employees with 1% missing values"

git add dvc.yaml dvc.lock metrics.json cv_metrics.json data/processed/.gitignore models/.gitignore
git commit -m "Add reproducible DVC pipeline with baseline model"
git tag -a model-v1 -m "Baseline Random Forest: 100 trees, depth 5"
```
