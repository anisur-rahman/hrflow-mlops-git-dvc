# Day 6 — Metrics, Branching and Model Versioning

**Estimated time:** 90 minutes
**Verified output:** [`verified-output/day6.log`](verified-output/day6.log)

## 1. Learning objectives

- Develop a candidate model on `feature/improve-model`.
- Compare it with production using `dvc metrics diff main`, `dvc params diff main`, `dvc diff main`.
- Apply **pre-agreed promotion criteria** — and reject a candidate that fails.
- Switch branches and restore the matching model with `dvc checkout`.
- Roll back to `model-v1` and to `data-v3`.
- Merge the passing candidate and tag `model-v3`.

## 2. Beginner-friendly explanation

A Git branch lets you try ideas without touching `main`. Because `dvc.lock`
lives in Git, **each branch carries its own model version**: switching
branches changes the lock file, and `dvc checkout` swaps the model file to
match. Model versioning is just Git versioning of `dvc.lock`.

**Promotion criteria must be written down before you look at the result**,
otherwise it's easy to talk yourself into a worse model. Ours are in
[`scripts/check_promotion.py`](../scripts/check_promotion.py):

1. Cross-validated F1 must improve by **at least +0.02**.
2. Cross-validated ROC-AUC may drop by **at most 0.01**.

## 3. Real-world HR example

Production (`model-v2`) misses 70% of employees who actually leave (recall
0.30). The data scientist tries two ideas on a feature branch. The first
fails the criteria and is rejected. The second — giving the minority "Yes"
class more weight — catches 71% of leavers. HR accepts more false alarms in
exchange, because a retention conversation costs far less than replacing an
employee. That trade-off is documented in the merge.

## 4. Model versioning diagram

```mermaid
gitGraph
    commit id: "data-v4" tag: "data-v4"
    commit id: "Baseline" tag: "model-v1"
    commit id: "rf-large" tag: "model-v2"
    branch feature/improve-model
    commit id: "Candidate A: rejected"
    commit id: "Candidate B: passes"
    checkout main
    merge feature/improve-model id: "Promote B" tag: "model-v3"
```

## 5. Exact terminal commands

```bash
source .venv/bin/activate

git switch -c feature/improve-model

# Candidate A: more trees, larger leaves
sed -i '' -e 's/n_estimators: 200/n_estimators: 300/' -e 's/min_samples_leaf: 1/min_samples_leaf: 5/' params.yaml
dvc repro
dvc params diff main
dvc metrics diff main
dvc diff main
python scripts/check_promotion.py main      # FAIL
git add params.yaml dvc.lock metrics.json cv_metrics.json
git commit -m "Candidate A: 300 trees, min_samples_leaf 5 (rejected: CV F1 -0.0106)"

# Candidate B: also weight the minority class
sed -i '' 's/^  class_weight:.*$/  class_weight: balanced/' params.yaml
dvc repro
dvc params diff main
dvc metrics diff main
python scripts/check_promotion.py main      # PASS
git add params.yaml dvc.lock metrics.json cv_metrics.json
git commit -m "Candidate B: balanced class weights (passes promotion criteria)"
dvc push

# Switch back to production and restore its model
git switch main
dvc status            # model file no longer matches main's dvc.lock
dvc checkout
python -m src.predict

# Model rollback
git switch --detach model-v1 && dvc checkout
python -m src.predict

# Dataset rollback
git switch --detach data-v3 && dvc checkout
tail -n +2 data/raw/employees.csv | wc -l   # 20

# Back to main, then promote
git switch main && dvc checkout
git merge --no-ff feature/improve-model -m "Merge feature/improve-model: promote balanced Random Forest"
dvc checkout
git tag -a model-v3 -m "Balanced Random Forest: 300 trees, depth 10, min_samples_leaf 5"
dvc metrics diff model-v2
dvc status -c
```

## 6. File names and directory locations

| Path | Role |
|---|---|
| `scripts/check_promotion.py` | Encodes the promotion criteria; exit 0 = promote |
| `dvc.lock` | Differs per branch / tag → defines which model is "current" |
| `models/attrition_model.pkl` | Swapped by `dvc checkout` to match `dvc.lock` |

## 7. Complete source code

`scripts/check_promotion.py`

```python
"""Decide whether the candidate model in the workspace may replace production.

Promotion criteria (agreed *before* training a candidate):
  1. Cross-validated F1 improves by at least MIN_F1_GAIN.
  2. Cross-validated ROC-AUC drops by no more than MAX_AUC_DROP.

Only cross-validation metrics (training data) are used to decide. Test-set
metrics in metrics.json are reported afterwards as an independent check.

Usage:
    python scripts/check_promotion.py            # compare with branch main
    python scripts/check_promotion.py model-v2   # compare with any Git ref
Exit code 0 means "promote", 1 means "do not promote".
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

MIN_F1_GAIN = 0.02
MAX_AUC_DROP = 0.01
CV_METRICS_FILE = "cv_metrics.json"


def load_metrics_at(ref: str) -> dict[str, float]:
    """Read cv_metrics.json as it was committed at a Git ref."""
    content = subprocess.check_output(["git", "show", f"{ref}:{CV_METRICS_FILE}"])
    return json.loads(content)


def main() -> int:
    production_ref = sys.argv[1] if len(sys.argv) > 1 else "main"
    production = load_metrics_at(production_ref)
    candidate = json.loads(Path(CV_METRICS_FILE).read_text(encoding="utf-8"))

    f1_gain = candidate["cv_f1"] - production["cv_f1"]
    auc_drop = production["cv_roc_auc"] - candidate["cv_roc_auc"]
    f1_ok = f1_gain >= MIN_F1_GAIN
    auc_ok = auc_drop <= MAX_AUC_DROP

    print(f"Comparing workspace candidate with {production_ref}")
    print(f"CV F1 gain: {f1_gain:+.4f} (need >= +{MIN_F1_GAIN:.4f}) ->", "PASS" if f1_ok else "FAIL")
    print(f"CV ROC-AUC drop: {auc_drop:+.4f} (allowed <= {MAX_AUC_DROP:.4f}) ->", "PASS" if auc_ok else "FAIL")
    print("Decision:", "PROMOTE" if f1_ok and auc_ok else "DO NOT PROMOTE")
    return 0 if f1_ok and auc_ok else 1


if __name__ == "__main__":
    sys.exit(main())
```

`params.yaml` at `model-v3`

```yaml
preprocess:
  test_size: 0.2
  random_state: 42

train:
  n_estimators: 300
  max_depth: 10
  min_samples_split: 2
  min_samples_leaf: 5
  class_weight: balanced
  cv_folds: 5
  random_state: 42
```

## 8. Expected output

- After `git switch main`, `dvc status` reports the model as modified until
  you run `dvc checkout`.
- After `dvc checkout`, `md5 -q models/attrition_model.pkl` equals the md5
  recorded in `dvc.lock`.
- At `data-v3`, `models/` and `data/processed/` are **empty** — the pipeline
  didn't exist yet in that commit, so DVC removes those files.

## 9. Actual verified output

**Candidate A — rejected**

```text
$ dvc params diff main
Path         Param                   main    workspace
params.yaml  train.min_samples_leaf  1       5
params.yaml  train.n_estimators      200     300

$ dvc metrics diff main      (selected rows)
cv_metrics.json  cv_f1         0.4326  0.422        -0.0106
cv_metrics.json  cv_roc_auc    0.8405  0.847        0.0065
metrics.json     f1            0.4116  0.3926       -0.019

CV F1 gain: -0.0106 (need >= +0.0200) -> FAIL
CV ROC-AUC drop: -0.0065 (allowed <= 0.0100) -> PASS
```

**Candidate B — passes**

```text
$ dvc params diff main
Path         Param                   main    workspace
params.yaml  train.class_weight      -       balanced
params.yaml  train.min_samples_leaf  1       5
params.yaml  train.n_estimators      200     300

$ dvc metrics diff main
Path             Metric                           main    workspace    Change
metrics.json     accuracy                         0.837   0.787        -0.05
metrics.json     confusion_matrix.false_negative  135     55           -80
metrics.json     confusion_matrix.false_positive  28      158          130
metrics.json     confusion_matrix.true_positive   57      137          80
metrics.json     f1                               0.4116  0.5626       0.151
metrics.json     precision                        0.6706  0.4644       -0.2062
metrics.json     recall                           0.2969  0.7135       0.4166
metrics.json     roc_auc                          0.8311  0.8369       0.0058
cv_metrics.json  cv_f1                            0.4326  0.5693       0.1367
cv_metrics.json  cv_recall                        0.3143  0.726        0.4117
cv_metrics.json  cv_roc_auc                       0.8405  0.8437       0.0032

CV F1 gain: +0.1367 (need >= +0.0200) -> PASS
CV ROC-AUC drop: -0.0032 (allowed <= 0.0100) -> PASS
```

**Branch switch restores the right model**

```text
$ md5 -q models/attrition_model.pkl          # on feature branch
ad6dc2e7f5f06420e38b45d2bd1a8932
$ git switch main
$ dvc status
train:
	changed outs:
		modified:           models/attrition_model.pkl
$ dvc checkout
M       models/attrition_model.pkl
$ md5 -q models/attrition_model.pkl && grep -A2 'path: models/attrition_model.pkl' dvc.lock | tail -1
2ef93661fea18ecfc829f270dd2d41b6
      md5: 2ef93661fea18ecfc829f270dd2d41b6
```

**Rollbacks**

```text
$ git switch --detach model-v1 && dvc checkout
HEAD is now at f21e024 Add reproducible DVC pipeline with baseline model
M       models/attrition_model.pkl
$ python -m src.predict
Prediction: {'attrition': 'Yes', 'probability_of_leaving': 0.6345}

$ git switch --detach data-v3 && dvc checkout
M       data/raw/employees.csv
D       data/processed/test.csv
D       data/processed/train.csv
D       models/attrition_model.pkl
      20
```

**Promotion**

```text
$ git merge --no-ff feature/improve-model -m 'Merge feature/improve-model: promote balanced Random Forest'
 cv_metrics.json | 10 +++++-----
 dvc.lock        | 22 +++++++++++-----------
 metrics.json    | 18 +++++++++---------
 params.yaml     |  6 +++---

$ git log --oneline --graph --decorate
*   f4bce0a (HEAD -> main, tag: model-v3) Merge feature/improve-model: promote balanced Random Forest
|\
| * 7667eeb (feature/improve-model) Candidate B: balanced class weights (passes promotion criteria)
| * 69cc661 Candidate A: 300 trees, min_samples_leaf 5 (rejected: CV F1 -0.0106)
|/
* e94f645 (tag: model-v2) Promote rf-large experiment (best cross-validated F1)
* f21e024 (tag: model-v1) Add reproducible DVC pipeline with baseline model
```

**Model version history (all numbers verified):**

| Tag | Params | cv_f1 | cv_roc_auc | test precision | test recall | test f1 | test roc_auc | Same sample employee: P(leave) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| model-v1 | 100 trees, depth 5 | 0.2324 | 0.8403 | 0.7600 | 0.0990 | 0.1751 | 0.8204 | 0.6345 |
| model-v2 | 200 trees, depth 10 | 0.4326 | 0.8405 | 0.6706 | 0.2969 | 0.4116 | 0.8311 | 0.7730 |
| model-v3 | 300 trees, depth 10, leaf 5, balanced | 0.5693 | 0.8437 | 0.4644 | 0.7135 | 0.5626 | 0.8369 | 0.9233 |

**Trade-off:** model-v3 flags 158 false positives on the test set (vs 28) in
exchange for finding 137 of 192 leavers (vs 57). Accuracy falls from 0.837 to
0.787. This is acceptable only because the business goal is recall on
leavers; with a different goal, the criteria (and the decision) would differ.

## 10. Common errors and solutions

| Symptom | Cause | Fix |
|---|---|---|
| Predictions didn't change after `git switch` | Forgot `dvc checkout` | Run it; or enable `git` hooks with `dvc install` |
| Merge conflict in `dvc.lock` | Both branches retrained | Resolve `params.yaml`, then `dvc repro` to regenerate the lock (never hand-edit hashes) |
| `predict.py`: "Refusing to load ... hash does not match" | Model file is from another version | `dvc checkout` |
| `sed` didn't change `class_weight` | `dvc exp apply` rewrote `null` as an empty value | Match the key, not the value: `s/^  class_weight:.*$/.../` |

## 11. Git and DVC concepts

- **Feature branch** — isolated line of work; carries its own `dvc.lock`.
- **`dvc metrics diff <rev>`** / **`dvc params diff <rev>`** — compare against any branch or tag.
- **`dvc diff <rev>`** — which DVC-tracked files differ (here: only the model).
- **`--no-ff` merge** — keeps a visible merge commit that marks the promotion.
- **`dvc install`** — installs Git hooks that run `dvc checkout` after `git checkout` automatically.

## 12. Interview questions and answers

1. **How do you version models with DVC?** The model is a pipeline output; its hash is in `dvc.lock`, which Git versions. Tags name important versions.
2. **How do you roll back a model in production?** `git switch --detach model-v1 && dvc checkout` (or `dvc pull` on a fresh machine).
3. **How did you decide to promote?** Pre-agreed criteria on cross-validated F1 and ROC-AUC, checked by a script; the first candidate failed and was not merged.
4. **What happens to the model file on `git switch`?** Nothing until `dvc checkout`, which swaps it to match the branch's `dvc.lock`.
5. **How do you resolve a `dvc.lock` conflict?** Resolve the inputs, then regenerate with `dvc repro`; don't edit hashes by hand.

## 13. Daily summary to memorize

> "I trained candidates on a feature branch and compared them to main with
> `dvc metrics diff` and `dvc params diff`. Promotion criteria were fixed
> beforehand. Candidate A failed and stayed unmerged; candidate B raised
> cross-validated F1 from 0.43 to 0.57 and was merged and tagged `model-v3`.
> I verified rollback to `model-v1` and `data-v3` by checking file hashes."

## 14. Practice exercises

1. `git switch --detach model-v2 && dvc checkout && python -m src.predict`. Compare with the table.
2. Run `python scripts/check_promotion.py model-v1` on `main`. Should model-v3 have been promoted over v1?
3. Create `feature/try-depth-15`, set `max_depth: 15`, run `dvc repro` and the promotion check. Delete the branch if it fails.
4. In a throwaway clone, run `dvc install`, switch branches, and observe that `dvc checkout` now runs automatically via the Git `post-checkout` hook. (There is no uninstall flag; delete the hook files in `.git/hooks/` to remove them.)

## 15. Git commit commands

```bash
git add params.yaml dvc.lock metrics.json cv_metrics.json
git commit -m "Candidate B: balanced class weights (passes promotion criteria)"

git switch main
git merge --no-ff feature/improve-model -m "Merge feature/improve-model: promote balanced Random Forest"
git tag -a model-v3 -m "Balanced Random Forest: 300 trees, depth 10, min_samples_leaf 5"
dvc push
```
