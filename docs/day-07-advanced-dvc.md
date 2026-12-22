# Day 7 — Advanced DVC, Collaboration and Reproducibility

**Estimated time:** 2 hours
**Verified output:** [`verified-output/day7.log`](verified-output/day7.log)

## 1. Learning objectives

- Read the cache layout and explain content-addressable storage.
- Demonstrate file-level deduplication.
- Recover a deleted dataset (from cache) and a deleted model (from remote).
- Diagnose missing remote objects.
- Understand cache link types (reflink, hardlink, symlink, copy).
- Explain `dvc gc` safely using `--dry` only.
- Share code, tags and experiments through a local bare Git repository.
- Run a fresh-clone reproducibility test.

## 2. Beginner-friendly explanation

**Content-addressable storage** means a file's *name* in the cache is its
*hash*. Two consequences:

1. **Deduplication** — identical files have identical hashes, so they are stored once.
2. **Integrity** — if a byte changes, the hash changes; corrupted data can't silently pass as the right version.

**Cache vs workspace:** the workspace (`data/`, `models/`) is what you see and
use. The cache (`.dvc/cache`) is DVC's private store of *every* version.
`dvc checkout` links or copies the right cache object into the workspace.

**Link types:** on macOS APFS, DVC uses **reflinks** (copy-on-write clones):
instant, and they take no extra space until modified. Other options are
`hardlink`, `symlink` (set `cache.type`; files become read-only links) and
`copy` (safe but doubles disk use).

**Garbage collection (`dvc gc`)** deletes cache objects that no longer
referenced by the revisions you tell it to keep. It is **destructive** — an
object deleted from the cache *and* the remote is gone forever. Always run
with `--dry` first, and keep history with `--all-tags --all-branches
--all-experiments` (or `-A` for every commit).

## 3. Real-world HR example

A laptop's disk is full. The engineer wants to free space but must keep every
dataset and model that an auditor might request (anything tagged). A dry-run
`dvc gc --all-tags --all-branches --all-experiments --dry` shows exactly
which 15 untagged intermediate objects would be removed — and that tagged
versions are safe — before anything is deleted.

## 4. Team collaboration diagram

```mermaid
flowchart LR
    A["Developer A<br/>project folder"] -- "git push localbare<br/>branches + tags" --> BARE[("~/git-storage/<br/>hrflow-mlops-git-dvc.git")]
    A -- "dvc exp push localbare" --> BARE
    A -- "dvc push" --> R[("~/dvc-storage/hrflow")]
    BARE -- "git clone / dvc exp pull origin" --> C["Developer C<br/>/tmp/developer-c"]
    R -- "dvc pull" --> C
    C -- "git push origin branch" --> BARE
    BARE -- "git fetch localbare" --> A
```

## 5. Exact terminal commands

```bash
source .venv/bin/activate

# Cache internals
dvc cache dir
dvc doctor
dvc config cache.type
find .dvc/cache/files -type f | wc -l
du -sh .dvc/cache ~/dvc-storage/hrflow
md5 data/raw/employees.csv && cat data/raw/employees.csv.dvc
ls -la .dvc/cache/files/md5/57/

# Garbage collection — DRY RUN ONLY
dvc gc --workspace --dry
dvc gc --all-tags --all-branches --all-experiments --dry

# Local bare Git repository
mkdir -p "$HOME/git-storage"
git init --bare "$HOME/git-storage/hrflow-mlops-git-dvc.git"
git remote add localbare "$HOME/git-storage/hrflow-mlops-git-dvc.git"
git push localbare main feature/improve-model
git push localbare --tags
dvc push
dvc exp push localbare rf-small rf-medium rf-large
git ls-remote localbare
dvc status -c

# Developer C
git clone ~/git-storage/hrflow-mlops-git-dvc.git /tmp/developer-c/hrflow-mlops-git-dvc
cd /tmp/developer-c/hrflow-mlops-git-dvc
dvc pull

# Dataset recovery (cache still has it)
rm data/raw/employees.csv && dvc checkout

# Model recovery (cache AND workspace deleted; remote has it)
rm -rf .dvc/cache models/attrition_model.pkl
dvc pull models/attrition_model.pkl

# Deduplication
cp data/raw/employees.csv data/raw/employees_copy.csv
dvc add data/raw/employees_copy.csv
grep md5 data/raw/employees.csv.dvc data/raw/employees_copy.csv.dvc
find .dvc/cache/files -name 'e948befe282cf1555ef5c8d67d6db5'
dvc remove data/raw/employees_copy.csv.dvc && rm data/raw/employees_copy.csv

# Missing remote objects (an empty remote)
mkdir -p /tmp/empty-remote
dvc remote add --local empty /tmp/empty-remote
rm -rf .dvc/cache data/processed/train.csv
dvc pull -r empty data/processed/train.csv     # fails
dvc status -c -r empty
dvc remote remove --local empty && dvc pull

# Experiment sharing
dvc exp pull origin rf-large rf-small rf-medium
dvc exp list --all-commits
dvc exp show --all-commits
```

## 6. File names and directory locations

| Path | Purpose |
|---|---|
| `.dvc/cache/files/md5/<2>/<30>` | Cache object (read-only, named by MD5) |
| `~/dvc-storage/hrflow/files/md5/...` | DVC remote (same layout) |
| `~/git-storage/hrflow-mlops-git-dvc.git` | Local bare Git repository (shared "server") |
| `refs/exps/<baseline>/<name>` | Experiment refs pushed to a Git remote |
| `/tmp/developer-c/...` | Simulated teammate clone |

## 7. Complete source code

`scripts/verify_project.sh` — the health check used at the end of the project:

```bash
#!/usr/bin/env bash
# Check that Git, DVC, the pipeline and the tests are all healthy.
# Usage: bash scripts/verify_project.sh
set -uo pipefail

cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate

failures=0
check() {
  local description="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    echo "PASS  $description"
  else
    echo "FAIL  $description"
    failures=$((failures + 1))
  fi
}

check "Git repository initialised"            git rev-parse --is-inside-work-tree
check "DVC repository initialised"            test -d .dvc
check "Raw dataset tracked by DVC"            test -f data/raw/employees.csv.dvc
check "Raw dataset ignored by Git"            git check-ignore -q data/raw/employees.csv
check "Pipeline lock file exists"             test -f dvc.lock
check "Data tags data-v1..data-v4 exist"      bash -c 'for t in data-v1 data-v2 data-v3 data-v4; do git rev-parse -q --verify "refs/tags/$t"; done'
check "Model tags model-v1..model-v3 exist"   bash -c 'for t in model-v1 model-v2 model-v3; do git rev-parse -q --verify "refs/tags/$t"; done'
check "DVC remote configured"                 bash -c 'dvc remote list | grep -q localstorage'
check "Workspace matches dvc.lock"            bash -c 'dvc status | grep -q "up to date"'
check "Cache matches remote"                  bash -c 'dvc status -c | grep -q "in sync"'
check "Model file present"                    test -f models/attrition_model.pkl
check "Trusted model loads and predicts"      python -m src.predict
check "Unit tests pass"                       python -m pytest -q

echo
if [ "$failures" -eq 0 ]; then
  echo "All checks passed."
else
  echo "$failures check(s) failed."
  exit 1
fi
```

`scripts/run_pipeline.sh`

```bash
#!/usr/bin/env bash
# Restore data if needed, reproduce the DVC pipeline and show the results.
# Usage: bash scripts/run_pipeline.sh [--force]
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate

if [ ! -f data/raw/employees.csv ]; then
  echo "Raw dataset missing - pulling it from the DVC remote"
  dvc pull data/raw/employees.csv.dvc
fi

if [ "${1:-}" = "--force" ]; then
  dvc repro --force
else
  dvc repro
fi

echo
echo "== Pipeline graph =="
dvc dag
echo
echo "== Metrics =="
dvc metrics show
echo
echo "== Sample prediction =="
python -m src.predict
```

## 8. Expected output

- Cache objects are read-only (`-r--r--r--`).
- `dvc gc ... --dry` prints `Removing ...` lines but deletes nothing.
- The copied file has the **same** MD5 as the original; only one cache object exists.
- Pulling from an empty remote fails with a "missing cache files" warning.

## 9. Actual verified output

```text
$ dvc doctor | grep -E 'DVC version|Platform|Cache types|Cache directory|Remotes'
DVC version: 3.67.1 (pip)
Platform: Python 3.12.12 on macOS-26.6.2-arm64-arm-64bit
Cache types: reflink, hardlink, symlink
Cache directory: apfs on /dev/disk3s1s1
Remotes: local

$ find .dvc/cache/files -type f | wc -l
      25
$ du -sh .dvc/cache ~/dvc-storage/hrflow
 41M	.dvc/cache
 27M	~/dvc-storage/hrflow

$ md5 data/raw/employees.csv
MD5 (data/raw/employees.csv) = 57e948befe282cf1555ef5c8d67d6db5
$ ls -la .dvc/cache/files/md5/57/
-r--r--r--@  1 anisur  staff  211037 Dec 22 17:18 e948befe282cf1555ef5c8d67d6db5

$ dvc gc --workspace --dry
WARNING: This will remove all cache except items used in the workspace of the current repo.
Removing .../.dvc/cache/files/md5/32/139fdb67ea8140970c17b475f721f3     <- data-v2!
Removing .../.dvc/cache/files/md5/2e/ec47d1bf0878f7e561d1d7ed5ef5b3     <- data-v1!
...
Removed 21 objects from repo cache.     (dry run: nothing was actually removed)

$ dvc gc --all-tags --all-branches --all-experiments --dry
Removed 15 objects from repo cache.     (dry run; tagged datasets/models are kept)
```

`--workspace` alone would have deleted **data-v1 and data-v2** from the
cache. Keeping tags, branches and experiments reduces the list to 15 untagged
intermediates (e.g. the `n_estimators: 150` demo model and the first `data-v4`
attempt).

```text
$ git push localbare --tags
 * [new tag]         data-v1 -> data-v1
 ...
 * [new tag]         model-v3 -> model-v3

$ dvc exp push localbare rf-small rf-medium rf-large
Pushed experiment rf-small, rf-medium and rf-large to Git remote 'localbare'.

$ git ls-remote localbare | grep exps
a8d8ecf0...	refs/exps/f2/1e024e319c56ddd6059341c9564858e79362b6/rf-large
2a4e5933...	refs/exps/f2/1e024e319c56ddd6059341c9564858e79362b6/rf-medium
93014886...	refs/exps/f2/1e024e319c56ddd6059341c9564858e79362b6/rf-small

# ---- Developer C ----
$ dvc pull
A       data/processed/test.csv
A       data/processed/train.csv
A       data/raw/employees.csv
A       models/attrition_model.pkl
4 files fetched and 4 files added

$ rm -rf .dvc/cache models/attrition_model.pkl && dvc status
train:
	changed outs:
		not in cache:       models/attrition_model.pkl
$ dvc pull models/attrition_model.pkl && md5 -q models/attrition_model.pkl
1 file fetched and 1 file added
ad6dc2e7f5f06420e38b45d2bd1a8932

$ grep md5 data/raw/employees.csv.dvc data/raw/employees_copy.csv.dvc
data/raw/employees.csv.dvc:- md5: 57e948befe282cf1555ef5c8d67d6db5
data/raw/employees_copy.csv.dvc:- md5: 57e948befe282cf1555ef5c8d67d6db5
$ find .dvc/cache/files -name 'e948befe282cf1555ef5c8d67d6db5'
.dvc/cache/files/md5/57/e948befe282cf1555ef5c8d67d6db5        <- one object, two files

$ dvc pull -r empty data/processed/train.csv
WARNING: Some of the cache files do not exist neither locally nor on remote. Missing cache files:
md5: b22199fb1403cf358d14035cd32756ec
ERROR: failed to pull data from the cloud - Checkout failed for following targets:
data/processed/train.csv

$ dvc exp pull origin rf-large rf-small rf-medium
$ dvc exp list --all-commits
model-v1:
	2a4e593 [rf-medium]
	9301488 [rf-small]
	a8d8ecf [rf-large]

$ dvc fetch --all-tags          # in another fresh clone
6 files fetched
# data-v4 and model-v1..v3 restorable; data-v1..v3 need per-tag pull (see Day 3)
```

The final fresh-clone reproducibility test is recorded in the
[README](../README.md#verified-results).

## 10. Common errors and solutions

See [troubleshooting.md](troubleshooting.md). Highlights:

| Symptom | Fix |
|---|---|
| `not in cache` | `dvc pull` (or `dvc fetch` + `dvc checkout`) |
| `Missing cache files` on pull | Object was never pushed — run `dvc push` on the machine that has it |
| Disk full from cache | `dvc gc --all-tags --all-branches --all-experiments --dry`, review, then decide |
| Teammate can't see experiments | `dvc exp push <git-remote> <name>`; they run `dvc exp pull` |

## 11. Git and DVC concepts

- **Content-addressable storage**, **deduplication**, **integrity by hash**.
- **Cache vs workspace vs remote** — three locations, three commands (`checkout`, `push`, `fetch`).
- **Link types** — `reflink` → `hardlink` → `symlink` → `copy`.
- **`dvc gc`** — keep-sets: `-w`, `-a`, `-T`, `-A`, `--all-experiments`, `--rev`; `-c` also deletes from the remote (dangerous).
- **Bare repository** — a Git repo with no working tree, used as a shared server.
- **Git and DVC synchronization** — always `dvc push` *and* `git push`; pushing only Git leaves teammates with dangling pointers.

## 12. Interview questions and answers

1. **What is deduplication in DVC?** Identical content has the same hash, so it's stored once in the cache and remote.
2. **How do you recover a deleted model file?** `dvc checkout` if the cache has it, otherwise `dvc pull`.
3. **Is `dvc gc` safe?** Only with the right keep flags; run `--dry` first and never use `-c` without a backup.
4. **How do you share experiments?** `dvc exp push <git remote> <exp>`; teammates `dvc exp pull`.
5. **How do you prove reproducibility?** Fresh clone → install pinned deps → `dvc pull` → `dvc repro --force` → `git diff dvc.lock` is empty.

## 13. Daily summary to memorize

> "DVC's cache is content-addressable, so identical files are stored once and
> every version is verifiable by hash. I recovered a deleted dataset from the
> cache and a deleted model from the remote, reproduced a missing-object error
> with an empty remote, and dry-ran garbage collection to prove tagged
> versions are kept. I shared branches, tags and experiments via a bare Git
> repo, and a fresh clone reproduced the pipeline with identical hashes."

## 14. Practice exercises

1. In a throwaway clone, set `dvc config cache.type symlink`, run `dvc checkout --relink` and inspect `ls -la data/raw`.
2. Compare the `--dry` lists of `dvc gc -w` and `dvc gc -A`. Which objects differ?
3. Add `employees_copy.csv` with `dvc add` in a clone and check `du -sh .dvc/cache` before and after.
4. Push a new experiment from a clone with `dvc exp push origin NAME`, then `dvc exp pull localbare NAME` in the main project.

## 15. Git commit commands

```bash
# Day 7 changes only remotes and refs; nothing new to commit except docs.
git push localbare main feature/improve-model
git push localbare --tags
dvc exp push localbare rf-small rf-medium rf-large
dvc push
```
