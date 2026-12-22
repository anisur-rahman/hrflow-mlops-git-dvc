# Troubleshooting

Issues marked **(hit in this project)** actually happened while building it;
see the linked verified logs.

## Environment

| Symptom | Cause | Fix |
|---|---|---|
| `command not found: dvc` | venv not active | `source .venv/bin/activate` |
| `python3.12: command not found` | Python 3.12 missing | `brew install python@3.12`, then `bash scripts/setup.sh` |
| `ModuleNotFoundError: No module named 'src'` | Ran `python src/x.py` | Run from project root: `python -m src.x` |

## Data and cache

| Symptom | Cause | Fix |
|---|---|---|
| `Checkout failed ... Is your cache up to date?` | Object not in local cache | `dvc pull`; if that fails, check `dvc status -c` |
| `Missing cache files ... neither locally nor on remote` | Never pushed | `dvc push` on the machine that produced it **(hit, Day 7 demo)** |
| `git status` clean but data changed | CSV is git-ignored | Use `dvc status` |
| `output ... is already tracked by SCM` | File was committed to Git | `git rm --cached FILE`, commit, then `dvc add` |
| Data didn't change after `git switch` | Forgot second step | `dvc checkout` (or `dvc install` hooks) |

## Remotes

| Symptom | Cause | Fix |
|---|---|---|
| `dvc push --all-tags` says "up to date" but old tags aren't in remote **(hit in this project)** | Those tags were committed before `.dvc/config` had a remote; DVC reads each revision's own config and skips it | Configure the remote before tagging. For old tags: `dvc remote add --local localstorage PATH`, then per tag `git switch --detach TAG && dvc push -r localstorage` (teammates: `dvc pull -r localstorage`). See [Day 3](day-03-remote-storage.md) |
| `WARNING: failed to collect 'data-v1', skipping` | Same root cause (`RemoteNotFoundError` at that revision) | Same fix |
| Teammate's `dvc pull` fails, yours works | Remote path is local to your machine | Use a shared location (NAS, SSH, S3) for real teams |

## Pipelines

| Symptom | Cause | Fix |
|---|---|---|
| `output ... is already specified in stage 'data/raw/employees.csv.dvc'` | Same file as `.dvc` output and stage output | Keep raw data as a dependency only |
| Stage reruns every time | Nondeterministic output | Fix seeds; avoid timestamps in outputs |
| `Stage 'X' is cached - skipping run` | Run-cache hit (not an error) | `dvc repro --force` to really rerun |
| `UndefinedMetricWarning: Precision is ill-defined` **(hit, Day 5)** | Model predicted no positives in a fold (`rf-small`) | Expected for a too-simple model; it's a signal, not a bug |
| Tests compare probabilities and fail by 1e-16 **(hit)** | Parallel trees (`n_jobs=-1`) sum in different orders | Compare with `np.testing.assert_allclose` |

## Parameters and experiments

| Symptom | Cause | Fix |
|---|---|---|
| `sed 's/class_weight: null/.../'` does nothing **(hit, Day 6)** | `dvc exp apply` rewrites `null` as an empty value | Match the key: `s/^  class_weight:.*$/  class_weight: balanced/` |
| `dvc exp list` empty | Experiments belong to an older baseline commit | `dvc exp list --all-commits` |
| `Experiment conflicts with existing experiment` | Name reused | New name or `dvc exp remove NAME` |

## Data generation

| Symptom | Cause | Fix |
|---|---|---|
| Integers written as `26.0` when missing values exist **(hit, Day 4)** | pandas converts int columns with NaN to float | Use nullable `Int64` (fixed in commit `4e5a259`) |

## Git

| Symptom | Fix |
|---|---|
| "You are in 'detached HEAD' state" | Normal for tags; `git switch main` to return |
| `git reset --hard` wiped an uncommitted edit **(hit)** | Commit or stash before resetting; never reset shared history |
| Conflict in `dvc.lock` | Resolve `params.yaml`/code, then `dvc repro`; never hand-edit hashes |

## Safety rules

- Never run `dvc gc` without `--dry` first; never add `-c` without a backup.
- Never delete `~/dvc-storage/hrflow` or `~/git-storage/...` — they hold history.
- Keep credentials in `.dvc/config.local` or environment variables.
