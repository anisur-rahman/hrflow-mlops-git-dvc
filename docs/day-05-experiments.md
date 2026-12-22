# Day 5 — Parameters and Experiment Tracking

**Estimated time:** 90 minutes
**Verified output:** [`verified-output/day5.log`](verified-output/day5.log)

## 1. Learning objectives

- Run isolated experiments with `dvc exp run --temp -n NAME -S key=value`.
- Compare experiments with `dvc exp show` and `dvc exp diff`.
- Use `dvc params diff` and `dvc metrics diff`.
- Select a model with **cross-validation**, keeping the test set independent.
- Apply the winner with `dvc exp apply`, commit it and tag `model-v2`.

## 2. Beginner-friendly explanation

An **experiment** is a pipeline run with different parameters that DVC saves
*without* creating a normal Git commit or branch. Behind the scenes DVC stores
each experiment as a hidden Git ref (`refs/exps/...`), so your branch history
stays clean.

- `-S train.n_estimators=50` overrides one value in `params.yaml` for that run only.
- `--temp` runs in a temporary copy of the repo, so your workspace is untouched.
- `-n rf-small` gives the experiment a readable name.

**How we choose a winner without cheating:** if you pick the model with the
best *test* score, the test set is no longer independent — you've tuned on
it. Here each run computes **5-fold stratified cross-validation on the
training set** (`cv_metrics.json`). We pick the best `cv_f1`, and only then
look at `metrics.json` (test set) as a final sanity check.

## 3. Real-world HR example

The HR director wants to catch more employees at risk of leaving, even at the
cost of some false alarms. That means we care about **recall and F1 on the
"Yes" class**, not accuracy. We try small, medium and large forests and pick
the one with the best cross-validated F1.

## 4. Experiment lifecycle diagram

```mermaid
flowchart LR
    base["main @ model-v1<br/>RF 100 trees, depth 5"] --> s["rf-small<br/>50 / 3"]
    base --> m["rf-medium<br/>100 / 5"]
    base --> l["rf-large<br/>200 / 10"]
    s & m & l --> cmp["dvc exp show<br/>rank by cv_f1"]
    cmp --> win["rf-large wins<br/>cv_f1 0.4326"]
    win --> apply["dvc exp apply rf-large"] --> commit["git commit<br/>tag model-v2"]
```

## 5. Exact terminal commands

```bash
source .venv/bin/activate

dvc exp run --temp -n rf-small  -S train.n_estimators=50  -S train.max_depth=3
dvc exp run --temp -n rf-medium -S train.n_estimators=100 -S train.max_depth=5
dvc exp run --temp -n rf-large  -S train.n_estimators=200 -S train.max_depth=10

dvc exp show
dvc exp show --md --keep 'Experiment|cv_f1|cv_roc_auc|cv_recall|cv_precision|^f1|^roc_auc|^recall|train.n_estimators|train.max_depth' --drop '.*'
dvc exp list
dvc exp diff rf-medium rf-large
dvc exp diff rf-medium rf-small

dvc exp apply rf-large
git status --short
dvc params diff
dvc metrics diff

git add params.yaml dvc.lock metrics.json cv_metrics.json
git commit -m "Promote rf-large experiment (best cross-validated F1)"
git tag -a model-v2 -m "Random Forest rf-large: 200 trees, depth 10 (selected by CV F1)"
dvc push
```

## 6. File names and directory locations

| Path | Role today |
|---|---|
| `params.yaml` | Overridden per experiment by `-S`; updated by `dvc exp apply` |
| `cv_metrics.json` | Model-selection metrics (training data, 5-fold CV) |
| `metrics.json` | Final independent test metrics |
| `.git/refs/exps/...` | Where DVC stores experiments (hidden Git refs) |

## 7. Complete source code

The cross-validation logic in `src/train.py`:

```python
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
```

`params.yaml` after `dvc exp apply rf-large` (DVC writes `null` as an empty value):

```yaml
preprocess:
  test_size: 0.2
  random_state: 42

train:
  n_estimators: 200
  max_depth: 10
  min_samples_split: 2
  min_samples_leaf: 1
  class_weight:
  cv_folds: 5
  random_state: 42
```

## 8. Expected output

`dvc exp show` lists `workspace`, `main` and the three named experiments
under `main`. `rf-medium` uses the same parameters as the baseline, so DVC
reuses the existing results (`Stage 'train' didn't change, skipping`).

## 9. Actual verified output

```text
$ dvc exp run --temp -n rf-small -S train.n_estimators=50 -S train.max_depth=3
Reproducing experiment 'rf-small'
Stage 'preprocess' didn't change, skipping
Running stage 'train':
UndefinedMetricWarning: Precision is ill-defined and being set to 0.0 due to no predicted samples.
train | Cross-validation metrics: {'cv_accuracy': 0.8085, 'cv_precision': 0.6, 'cv_recall': 0.0052, 'cv_f1': 0.0103, 'cv_roc_auc': 0.8263}
evaluate | Test metrics: {'accuracy': 0.808, 'precision': 0.0, 'recall': 0.0, 'f1': 0.0, ...}

$ dvc exp run --temp -n rf-medium -S train.n_estimators=100 -S train.max_depth=5
Stage 'train' didn't change, skipping
Stage 'evaluate' didn't change, skipping
```

The warning is real and informative: `rf-small` is so shallow that in some
CV folds it predicts **nobody** will leave.

**Experiment comparison (verified, `dvc exp show --md`):**

| Experiment | n_estimators | max_depth | cv_precision | cv_recall | **cv_f1** | cv_roc_auc | test recall | test f1 | test roc_auc |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rf-small | 50 | 3 | 0.6000 | 0.0052 | 0.0103 | 0.8263 | 0.0000 | 0.0000 | 0.8029 |
| rf-medium (= baseline) | 100 | 5 | 0.8411 | 0.1351 | 0.2324 | 0.8403 | 0.0990 | 0.1751 | 0.8204 |
| **rf-large** | 200 | 10 | 0.6975 | 0.3143 | **0.4326** | 0.8405 | 0.2969 | 0.4116 | 0.8311 |

```text
$ dvc exp diff rf-medium rf-large
Path             Metric        rf-medium    rf-large    Change
cv_metrics.json  cv_f1         0.2324       0.4326      0.2002
cv_metrics.json  cv_recall     0.1351       0.3143      0.1792
cv_metrics.json  cv_roc_auc    0.8403       0.8405      0.0002
metrics.json     f1            0.1751       0.4116      0.2365
metrics.json     recall        0.099        0.2969      0.1979

Path         Param               rf-medium    rf-large    Change
params.yaml  train.max_depth     5            10          5
params.yaml  train.n_estimators  100          200         100

$ dvc exp apply rf-large
Changes for experiment 'rf-large' have been applied to your current workspace.

$ dvc params diff
Path         Param               HEAD    workspace
params.yaml  train.max_depth     5       10
params.yaml  train.n_estimators  100     200

$ git commit ... && git tag -a model-v2 ...
e94f645 Promote rf-large experiment (best cross-validated F1)
```

**Decision:** `rf-large` has the best cross-validated F1 (0.4326 vs 0.2324).
The test set confirms the ranking (F1 0.4116 vs 0.1751) — but the test set
was not used to choose.

## 10. Common errors and solutions

| Error | Cause | Fix |
|---|---|---|
| `ERROR: Experiment conflicts with existing experiment 'rf-small'` | Name reused | Pick a new `-n` or `dvc exp remove rf-small` |
| `dvc exp list` is empty but `dvc exp show` has rows | Experiments are attached to the commit they started from (`model-v1`), and HEAD has moved | `dvc exp list --all-commits` / `dvc exp show --all-commits` |
| `dvc exp apply` fails: "uncommitted changes" | Workspace has edits | Commit or `git stash` first |
| `-S` has no effect | Key path wrong | Use the full dotted path, e.g. `train.max_depth` |

## 11. Git and DVC concepts

- **Experiment ref** — experiments live under `refs/exps/`, not as branches.
- **`--temp`** — runs in a temporary directory; workspace untouched.
- **`--queue` / `dvc queue start`** — alternative for batching many runs.
- **`dvc exp apply`** — copies an experiment's params, lock and outputs into the workspace.
- **`dvc exp branch NAME BRANCH`** — turn an experiment into a real Git branch.
- **Validation vs test** — select on CV (or a validation set), report on test.

## 12. Interview questions and answers

1. **How do you run an experiment without changing `params.yaml`?** `dvc exp run -S key=value` (with `--temp` to isolate the workspace).
2. **Where are DVC experiments stored?** As hidden Git refs under `refs/exps`, plus their outputs in the DVC cache.
3. **How do you compare two experiments?** `dvc exp diff A B`, or `dvc exp show` for a table.
4. **Why not choose the model with the best test score?** That leaks the test set into model selection and gives an optimistic estimate.
5. **How do you promote an experiment?** `dvc exp apply NAME`, then commit `params.yaml`, `dvc.lock`, and metrics, and tag it.

## 13. Daily summary to memorize

> "I ran three isolated Random Forest experiments with `dvc exp run --temp`,
> compared them with `dvc exp show` and `dvc exp diff`, and selected rf-large
> because it had the best 5-fold cross-validated F1 (0.43 vs 0.23). The test
> set was only used afterwards as confirmation. I applied it with
> `dvc exp apply`, committed and tagged `model-v2`."

## 14. Practice exercises

1. Run `dvc exp run --temp -n rf-xl -S train.n_estimators=400 -S train.max_depth=15`. Does it beat rf-large on `cv_f1`?
2. Run `dvc exp show --csv > /tmp/exps.csv` and open it in a spreadsheet.
3. Turn `rf-small` into a branch with `dvc exp branch rf-small exp/rf-small`, inspect it, then delete the branch.
4. Explain why `rf-medium` didn't retrain.

## 15. Git commit commands

```bash
git add params.yaml dvc.lock metrics.json cv_metrics.json
git commit -m "Promote rf-large experiment (best cross-validated F1)"
git tag -a model-v2 -m "Random Forest rf-large: 200 trees, depth 10 (selected by CV F1)"
dvc push
```
