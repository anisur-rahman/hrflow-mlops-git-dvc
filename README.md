# HRFlow MLOps — Git & DVC

A hands-on, seven-day learning project that uses an **employee attrition**
model to teach **Git and DVC**: versioning data, models and pipelines; local
remote storage; experiments; branching and rollback; and reproducibility.

Every hash, metric and command output in this repository came from real
runs on macOS (Apple Silicon), Python 3.12.12, DVC 3.67.1. Full logs:
[`docs/verified-output/`](docs/verified-output/).

> All employee data is **synthetic** (seeded generator). No real people or
> PII are involved. The model is for learning only, not for real HR decisions.

---

## Contents

- [Business use case](#business-use-case)
- [Objectives](#project-objectives)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Seven-day roadmap](#seven-day-learning-roadmap)
- [Dataset versions](#dataset-version-history)
- [Pipeline](#pipeline)
- [Experiments](#experiment-comparison)
- [Model versions](#model-version-history)
- [Verified results](#verified-results)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Command reference](#git-and-dvc-command-reference)
- [Limitations](#project-limitations)

## Business use case

An HR department wants to know which employees are likely to leave, so it can
start retention conversations early. As new employees join, the dataset
changes; the ML team must be able to say exactly which data, code and
parameters produced each model — and roll back any of them.

Features: age, salary, years of experience, department, job satisfaction
(1–4), work-life balance (1–4), monthly hours, years at company.
Target: `attrition` (Yes/No).

## Project objectives

Source/data/model versioning · rollback · content-addressable caching ·
deduplication · local remote storage · reproducible pipelines · dependency
tracking · incremental execution · hyperparameter management · experiment
tracking · model comparison · branching and merging · collaboration ·
troubleshooting and recovery.

## Architecture

```mermaid
flowchart TB
    dev["Developer (VS Code / Terminal)"]
    subgraph repo["hrflow-mlops-git-dvc"]
        code["Code + metadata<br/>src/, *.dvc, dvc.yaml, dvc.lock, params.yaml"]
        data["Data + models<br/>employees.csv, train/test.csv, attrition_model.pkl"]
        cache[(".dvc/cache")]
    end
    gh[("GitHub")]
    bare[("~/git-storage/hrflow-mlops-git-dvc.git")]
    remote[("~/dvc-storage/hrflow")]
    dev --> code
    code -- "git push" --> gh
    code -- "git push" --> bare
    data -- "dvc add / repro" --> cache
    cache -- "dvc push" --> remote
    remote -- "dvc pull" --> data
```

More diagrams (Git vs DVC, cache/remote, dataset versioning, pipeline,
experiments, model versioning, collaboration, end-to-end): [`docs/architecture.md`](docs/architecture.md).

## Technology stack

| Tool | Version (pinned) | Role |
|---|---|---|
| Python | 3.12.12 | Language |
| Git | 2.53 | Code + metadata versioning |
| DVC | 3.67.1 | Data, model, pipeline, experiment versioning |
| pandas / NumPy | 3.1.2 / 2.5.5 | Data handling |
| scikit-learn | 1.10.0 | Random Forest pipeline |
| joblib | 1.6.0 | Model serialization |
| PyYAML | 6.0.5 | Params / lock parsing |
| pytest | 9.2.0 | Tests |

No cloud, Docker, MLflow, Airflow or databases — storage is the local filesystem.

## Project structure

```text
hrflow-mlops-git-dvc/
├── .dvc/                       # DVC config (cache is git-ignored)
├── data/
│   ├── raw/
│   │   ├── employees.csv       # DVC-tracked (git-ignored)
│   │   └── employees.csv.dvc   # pointer, in Git
│   └── processed/              # train.csv, test.csv (pipeline outputs)
├── models/                     # attrition_model.pkl (pipeline output)
├── src/
│   ├── common.py               # shared constants and helpers
│   ├── generate_data.py        # seeded synthetic data
│   ├── preprocess.py           # stage 1
│   ├── train.py                # stage 2 (+ cross-validation)
│   ├── evaluate.py             # stage 3
│   └── predict.py              # hash-verified model loading + prediction
├── tests/                      # 42 pytest tests
├── scripts/
│   ├── setup.sh                # venv + pinned install
│   ├── run_pipeline.sh         # pull if needed, repro, show results
│   ├── verify_project.sh       # 13 health checks
│   └── check_promotion.py      # model promotion criteria
├── docs/                       # 7 daily guides, cheatsheets, interview prep
├── dvc.yaml  dvc.lock  params.yaml
├── metrics.json  cv_metrics.json
├── requirements.txt  pyproject.toml
└── README.md
```

## Installation

Requirements: macOS, Git, Python 3.12 (`brew install python@3.12`).

```bash
git clone https://github.com/anisur-rahman/hrflow-mlops-git-dvc.git
cd hrflow-mlops-git-dvc
bash scripts/setup.sh
source .venv/bin/activate
```

**Data access:** the DVC remote is a local folder (`~/dvc-storage/hrflow`) on
the author's machine. On that machine, `dvc pull` works immediately. On any
other machine, regenerate the data — it's seeded, so the hashes match:

```bash
mkdir -p ~/dvc-storage/hrflow                      # empty remote is fine
python -m src.generate_data --records 5000 --missing-rate 0.01 --output data/raw/employees.csv
dvc status                # employees.csv.dvc should NOT be listed as changed
dvc repro                 # rebuilds processed data, model and metrics
```

## Quick start

```bash
source .venv/bin/activate
dvc pull                         # or regenerate (see above)
dvc repro                        # "Data and pipelines are up to date."
dvc dag
dvc metrics show
python -m src.predict
python -m pytest -v
bash scripts/verify_project.sh
```

## Seven-day learning roadmap

| Day | Topic | Guide |
|---|---|---|
| 1 | Git & DVC fundamentals, `dvc add`, cache, `data-v1` | [day-01](docs/day-01-fundamentals.md) |
| 2 | Dataset versioning and rollback (`data-v2`, `data-v3`) | [day-02](docs/day-02-data-versioning.md) |
| 3 | Local DVC remote, clone-and-pull collaboration | [day-03](docs/day-03-remote-storage.md) |
| 4 | Pipeline with `dvc stage add`, `dvc.lock`, incremental runs (`data-v4`, `model-v1`) | [day-04](docs/day-04-ml-pipeline.md) |
| 5 | Experiments with `dvc exp`, CV-based selection (`model-v2`) | [day-05](docs/day-05-experiments.md) |
| 6 | Feature branch, promotion criteria, rollback (`model-v3`) | [day-06](docs/day-06-model-versioning.md) |
| 7 | Cache internals, dedup, recovery, gc (dry-run), bare remote, exp sharing | [day-07](docs/day-07-advanced-dvc.md) |

Also: [Git cheatsheet](docs/git-cheatsheet.md) · [DVC cheatsheet](docs/dvc-cheatsheet.md) ·
[75 interview questions + 20 scenarios](docs/interview-questions.md) ·
[Troubleshooting](docs/troubleshooting.md).

## Dataset version history

Generated by `src/generate_data.py` with seed 35. Smaller versions are exact
prefixes of larger ones.

| Tag | Records | Leavers | md5 (verified) |
|---|---:|---:|---|
| `data-v1` | 10 | 4 | `2eec47d1bf0878f7e561d1d7ed5ef5b3` |
| `data-v2` | 15 | 6 | `32139fdb67ea8140970c17b475f721f3` |
| `data-v3` | 20 | 8 | `a88bbe391570c6183a6241c55cbb340a` |
| `data-v4` | 5,000 | 962 (19.2%) | `57e948befe282cf1555ef5c8d67d6db5` |

`data-v4` includes ~1% missing numeric values (342 cells) to exercise imputation.

## Pipeline

```mermaid
flowchart LR
    raw["employees.csv"] --> pre["preprocess"] --> split["train.csv / test.csv"]
    split --> train["train"] --> model["attrition_model.pkl<br/>cv_metrics.json"]
    model --> ev["evaluate"] --> met["metrics.json"]
```

| Stage | Command | Deps | Params | Outputs |
|---|---|---|---|---|
| preprocess | `python -m src.preprocess` | raw CSV, `preprocess.py`, `common.py` | `preprocess.test_size`, `preprocess.random_state` | `train.csv` (4,000), `test.csv` (1,000) |
| train | `python -m src.train` | `train.csv`, `train.py`, `common.py` | `train` (all) | `attrition_model.pkl`, `cv_metrics.json` |
| evaluate | `python -m src.evaluate` | `test.csv`, model, `evaluate.py`, `common.py` | — | `metrics.json` |

- **Leakage prevention:** stratified split first; median imputation and
  one-hot encoding live inside the scikit-learn `Pipeline` (fitted on train
  only); `employee_id` is dropped.
- **Selection vs evaluation:** 5-fold stratified CV on the training set
  (`cv_metrics.json`) is used to choose models; the 1,000-row test set
  (`metrics.json`) is only reported.
- **Safe loading:** `predict.py` loads the pickle only if its MD5 matches `dvc.lock`.
- **Incremental execution (verified):** changing only `train.n_estimators`
  reran `train` + `evaluate` and skipped `preprocess`; reverting restored
  the old outputs from DVC's run-cache without retraining.

## Experiment comparison

Run from `model-v1` with `dvc exp run --temp`. Selection metric: **cv_f1**.

| Experiment | Trees | Depth | cv_precision | cv_recall | **cv_f1** | cv_roc_auc | test f1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| rf-small | 50 | 3 | 0.6000 | 0.0052 | 0.0103 | 0.8263 | 0.0000 |
| rf-medium | 100 | 5 | 0.8411 | 0.1351 | 0.2324 | 0.8403 | 0.1751 |
| **rf-large** ✅ | 200 | 10 | 0.6975 | 0.3143 | **0.4326** | 0.8405 | 0.4116 |

`rf-large` was applied and tagged `model-v2`.

## Model version history

Promotion criteria for `feature/improve-model` (fixed before training,
[`scripts/check_promotion.py`](scripts/check_promotion.py)): CV F1 must improve
by ≥ 0.02 and CV ROC-AUC may drop by ≤ 0.01.

| Version | Parameters | cv_f1 | cv_roc_auc | Test precision | Test recall | Test F1 | Test ROC-AUC | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `model-v1` | 100 trees, depth 5 | 0.2324 | 0.8403 | 0.7600 | 0.0990 | 0.1751 | 0.8204 | baseline |
| `model-v2` | 200 trees, depth 10 | 0.4326 | 0.8405 | 0.6706 | 0.2969 | 0.4116 | 0.8311 | promoted (exp) |
| Candidate A | 300 trees, depth 10, leaf 5 | 0.4220 | 0.8470 | 0.6795 | 0.2760 | 0.3926 | 0.8340 | **rejected** (CV F1 −0.0106) |
| `model-v3` | 300 trees, depth 10, leaf 5, `class_weight=balanced` | **0.5693** | 0.8437 | 0.4644 | **0.7135** | **0.5626** | 0.8369 | **current** (CV F1 +0.1367) |

Trade-off: `model-v3` finds 137 of 192 test-set leavers (v2: 57) but raises
false positives from 28 to 158; accuracy drops 0.837 → 0.787. Acceptable for
this use case because missing a leaver costs more than an extra conversation.

## Verified results

| Check | Result |
|---|---|
| `python -m pytest -v` | **42 passed** |
| `bash scripts/verify_project.sh` | **13/13 checks passed** |
| Rollback data-v1 / v2 / v3 / v4 | 10 / 15 / 20 / 5,000 rows |
| Rollback model-v1 | model md5 matches lock; P(leave) for sample = 0.6345 |
| Developer clone + `dvc pull` | 4 files restored |
| Cache recovery / remote recovery | dataset via `dvc checkout`; model via `dvc pull` |
| Deduplication | identical copy → same md5, one cache object |
| Experiments shared via bare repo | `refs/exps/.../rf-{small,medium,large}` pulled by second clone |
| `dvc gc` | **dry-run only**; nothing deleted |
| Fresh GitHub clone reproducibility | new venv → pinned install → `dvc pull` (4 files) → `dvc repro --force` → **`git status` clean: `dvc.lock` and metrics byte-identical**; 42 tests pass ([log](docs/verified-output/fresh-clone.log)) |
| Regenerate data without remote | `generate_data --records 5000 --missing-rate 0.01` → md5 `57e948be…6db5` = `data-v4` |

## Testing

```bash
python -m pytest -v
```

| File | Covers |
|---|---|
| `tests/test_data.py` | schema, required columns, unique IDs, valid target, record counts, seed reproducibility, prefix stability, missing values, tracked dataset |
| `tests/test_preprocess.py` | ID removal, target encoding, dedup, imputation hand-off, split sizes/stratification/reproducibility, error messages |
| `tests/test_train.py` | params, CV metrics, missing/unknown inputs, reproducibility, serialization, metrics generation |
| `tests/test_predict.py` | prediction format, risk ordering, missing fields, tampered-model refusal, hash lookup in `dvc.lock` |

Tests use temporary folders and never modify DVC-tracked files.

## Troubleshooting

Real issues hit while building this project and their fixes are in
[`docs/troubleshooting.md`](docs/troubleshooting.md), including:

- `dvc push --all-tags` silently skipping tags committed **before** the remote
  was configured (fixed with `.dvc/config.local` + per-tag push).
- `dvc exp apply` writing `null` as an empty value (broke a `sed` edit).
- pandas writing `26.0` for integer columns with missing values.

## Git and DVC command reference

| Task | Command |
|---|---|
| Track data | `dvc add data/raw/employees.csv && git add data/raw/employees.csv.dvc` |
| Version it | `git commit -m "..." && git tag -a data-vN -m "..."` |
| Restore a version | `git switch --detach TAG && dvc checkout` |
| Back up data | `dvc push` / check with `dvc status -c` |
| Get data | `dvc pull` |
| Run pipeline | `dvc repro` / `dvc repro --force` |
| See pipeline | `dvc dag` |
| Compare | `dvc metrics diff REV`, `dvc params diff REV`, `dvc diff REV` |
| Experiment | `dvc exp run --temp -n NAME -S train.max_depth=10` |
| Compare experiments | `dvc exp show`, `dvc exp diff A B` |
| Promote experiment | `dvc exp apply NAME` + commit |
| Share experiments | `dvc exp push REMOTE NAME`, `dvc exp pull REMOTE NAME` |
| Free space safely | `dvc gc -T -a --all-experiments --dry` |

Full lists: [Git](docs/git-cheatsheet.md) · [DVC](docs/dvc-cheatsheet.md).

## Git remotes in this repository

| Remote | URL | Purpose |
|---|---|---|
| `origin` | GitHub | Code + metadata (no data) |
| `localbare` | `~/git-storage/hrflow-mlops-git-dvc.git` | Day 7 shared-server simulation (incl. experiment refs) |

DVC remote: `localstorage` → `~/dvc-storage/hrflow` (author's machine).

## Project limitations

- **Synthetic data.** The attrition target is generated by a logistic formula
  plus noise; model quality says nothing about real HR data.
- **Local DVC remote.** `~/dvc-storage/hrflow` exists only on the author's
  Mac. Other users must regenerate data (seeded, hash-identical) or configure
  their own remote.
- **Old tags and `--all-tags`.** `data-v1..v3` predate the remote config; use
  per-tag `dvc pull -r localstorage` with a `config.local` remote (see Day 3).
- **Exact reproducibility** is verified with the pinned versions on macOS
  arm64. Other platforms or library versions may produce different model
  bytes (and therefore different hashes) even when metrics are similar.
- **Single test split.** Metrics come from one 1,000-row split; no
  confidence intervals.
- **Promotion criteria** are illustrative; a real team would include
  fairness checks, calibration and business sign-off.
