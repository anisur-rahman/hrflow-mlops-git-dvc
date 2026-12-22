# Day 3 — DVC Remote Storage and Collaboration

**Estimated time:** 90 minutes
**Verified output:** [`verified-output/day3.log`](verified-output/day3.log)

## 1. Learning objectives

- Configure a local DVC remote named `localstorage` at `~/dvc-storage/hrflow`.
- Use `dvc push`, `dvc pull`, `dvc fetch`, `dvc checkout` and `dvc status -c`.
- Simulate a second developer with `git clone` and recover the data.
- Download historical dataset versions.
- Explain Git remotes versus DVC remotes.
- Understand a real pitfall: **commits made before a remote was configured**.

## 2. Beginner-friendly explanation

So far the data lives only in `.dvc/cache` on your laptop. If the laptop
dies, the data is gone and your teammates can't get it either.

A **DVC remote** is a second copy of the cache somewhere else — S3, Google
Drive, an SSH server, or (in this project) simply another folder. It mirrors
the same `files/md5/xx/yyyy` layout.

| Command | Direction | What it does |
|---|---|---|
| `dvc push` | cache → remote | Upload objects the current commit needs |
| `dvc fetch` | remote → cache | Download objects into the cache only |
| `dvc checkout` | cache → workspace | Put the right version into `data/` |
| `dvc pull` | remote → workspace | `fetch` + `checkout` |
| `dvc status -c` | compare | What is in the cache but not the remote, and vice versa |

**Git remote vs DVC remote:** `git push` uploads commits (code + pointers) to
GitHub. It never uploads data. `dvc push` uploads data. You need both.

## 3. Real-world HR example

Priya (developer A) prepares the dataset; Sam (developer B) joins the team
next week. Sam clones the repo from GitHub and gets the code and the `.dvc`
pointers — but no employee data, which is exactly what you want when data is
sensitive. With access to the team's DVC remote, `dvc pull` gives Sam the
exact bytes Priya used.

## 4. Workflow diagram

```mermaid
sequenceDiagram
    participant A as Developer A (project folder)
    participant R as ~/dvc-storage/hrflow
    participant B as Developer B (/tmp/developer-b)
    A->>A: dvc remote add -d localstorage ~/dvc-storage/hrflow
    A->>R: dvc push
    A->>A: git commit .dvc/config
    B->>A: git clone (code + pointers only)
    Note over B: data/raw/ contains only employees.csv.dvc
    B->>R: dvc pull
    R-->>B: employees.csv (20 rows)
```

## 5. Exact terminal commands

```bash
source .venv/bin/activate

# Developer A: create and register the remote
mkdir -p "$HOME/dvc-storage/hrflow"
dvc remote add -d localstorage "$HOME/dvc-storage/hrflow"
dvc remote list
cat .dvc/config
dvc status -c
dvc push
dvc status -c
find "$HOME/dvc-storage/hrflow" -type f | sort
git add .dvc/config
git commit -m "Configure local DVC remote storage"

# Developer B: clone into a different folder
git clone ~/codebase/mlops/hrflow-mlops-git-dvc /tmp/developer-b/hrflow-mlops-git-dvc
cd /tmp/developer-b/hrflow-mlops-git-dvc
source ~/codebase/mlops/hrflow-mlops-git-dvc/.venv/bin/activate   # or create a new venv
ls data/raw/            # only employees.csv.dvc
dvc status -c           # "deleted: data/raw/employees.csv"
dvc pull
tail -n +2 data/raw/employees.csv | wc -l   # 20

# Restore from the local cache (no network needed)
rm data/raw/employees.csv
dvc checkout

# Download historical versions (see section 10 for why this needs care)
dvc remote add --local localstorage "$HOME/dvc-storage/hrflow"
git switch --detach data-v1 && dvc pull -r localstorage
git switch --detach data-v2 && dvc pull -r localstorage
git switch main && dvc checkout
```

## 6. File names and directory locations

| Path | Purpose |
|---|---|
| `~/dvc-storage/hrflow/files/md5/...` | The DVC remote (outside the project) |
| `.dvc/config` | Shared remote definition — **committed to Git** |
| `.dvc/config.local` | Machine-only settings — **ignored by Git** (`.dvc/.gitignore`) |
| `/tmp/developer-b/hrflow-mlops-git-dvc` | Simulated teammate's clone |

## 7. Complete source code

`.dvc/config` after today (committed):

```ini
[core]
    remote = localstorage
['remote "localstorage"']
    url = /Users/<you>/dvc-storage/hrflow
```

`.dvc/config.local` (not committed, per machine):

```ini
['remote "localstorage"']
    url = /Users/<you>/dvc-storage/hrflow
```

## 8. Expected output

- After `dvc push`: `1 file pushed` (only the current version is pushed).
- In the clone, before `dvc pull`: `ls data/raw/` shows only the `.dvc` file.
- After `dvc pull`: `A data/raw/employees.csv` and 20 rows.

## 9. Actual verified output

```text
$ dvc remote add -d localstorage "$HOME/dvc-storage/hrflow"
Setting 'localstorage' as a default remote.

$ dvc remote list
localstorage    ~/dvc-storage/hrflow        (default)

$ dvc status -c
	new:                data/raw/employees.csv

$ dvc push
1 file pushed

$ dvc status -c
Cache and remote 'localstorage' are in sync.

# ---- Developer B ----
$ ls data/raw/
employees.csv.dvc

$ dvc status -c
	deleted:            data/raw/employees.csv

$ dvc pull
A       data/raw/employees.csv
1 file fetched and 1 file added

$ tail -n +2 data/raw/employees.csv | wc -l
      20

$ rm data/raw/employees.csv && dvc checkout
A       data/raw/employees.csv
```

**A real problem we hit (and fixed):**

```text
$ dvc push --all-tags
Everything is up to date.          # but only data-v3 was in the remote!

$ dvc push -r localstorage --all-tags
WARNING: failed to collect 'data-v1', skipping
WARNING: failed to collect 'data-v2', skipping
WARNING: failed to collect 'data-v3', skipping

# Developer B could not open data-v1:
$ git switch -q --detach data-v1 && dvc checkout
ERROR: Checkout failed for following targets:
data/raw/employees.csv
Is your cache up to date?
```

The fix that worked — push / pull each historical tag explicitly:

```text
$ dvc remote add --local localstorage "$HOME/dvc-storage/hrflow"
$ for t in data-v1 data-v2 data-v3; do git switch -q --detach $t && dvc checkout -q && dvc push -r localstorage; done
data-v1: 1 file pushed
data-v2: 1 file pushed
data-v3: Everything is up to date.

# Developer B:
$ git switch -q --detach data-v1 && dvc pull -r localstorage && tail -n +2 data/raw/employees.csv | wc -l
M       data/raw/employees.csv
1 file fetched and 1 file modified
      10
```

## 10. Common errors and solutions

| Symptom | Cause | Fix |
|---|---|---|
| `ERROR: no remote specified` | No default remote | `dvc remote add -d NAME PATH` or `dvc push -r NAME` |
| `dvc push --all-tags` silently skips old tags | Tags `data-v1..v3` were committed **before** `.dvc/config` had a remote. DVC reads each revision's own config, finds no remote (`RemoteNotFoundError` internally) and skips it | Configure the remote **before** you start tagging. For old tags: add the remote to `.dvc/config.local` and `dvc push -r NAME` / `dvc pull -r NAME` per tag |
| `Checkout failed ... Is your cache up to date?` in a clone | Object never pushed, or not fetched | `dvc status -c`, then `dvc push` on the machine that has it |
| `dvc pull` works for you but not a teammate | Remote URL is a path on *your* machine | Use shared storage (network drive, S3, SSH) for real teams |

Tags created **after** the remote was committed (`data-v4`, `model-v1..v3`)
work correctly with `dvc fetch --all-tags` — verified on Day 7.

## 11. Git and DVC concepts

- **Git remote** (`git remote -v`) — where commits go. Holds code and pointers.
- **DVC remote** (`dvc remote list`) — where data objects go. Same layout as the cache.
- **Default remote** (`-d`) — used when you don't pass `-r`.
- **`config` vs `config.local`** — shared vs per-machine settings (credentials belong in `config.local`).
- **`fetch` vs `pull`** — fetch fills the cache only; pull also updates the workspace.

## 12. Interview questions and answers

1. **Does `git push` upload datasets?** No. It uploads `.dvc` pointers; `dvc push` uploads data.
2. **What does a new teammate run after cloning?** `pip install -r requirements.txt`, then `dvc pull`.
3. **`dvc fetch` vs `dvc pull`?** Fetch downloads into the cache; pull = fetch + checkout.
4. **How do you check whether everything is backed up?** `dvc status -c` — "in sync" means the remote has every object the workspace needs.
5. **Where would you put remote credentials?** `.dvc/config.local` or environment variables, never in committed `.dvc/config`.

## 13. Daily summary to memorize

> "I configured a local DVC remote, pushed the dataset, and simulated a second
> developer by cloning the repo. The clone had pointers but no data until
> `dvc pull`. I also found that tags committed before the remote existed are
> skipped by `dvc push --all-tags`, and fixed it by pushing each tag
> explicitly — so now I always configure the remote first."

## 14. Practice exercises

1. Run `dvc status -c` after deleting one file from `~/dvc-storage/hrflow`
   in a **copy** of the remote (never the real one). What does DVC report?
2. In the developer-B clone, run `dvc fetch` and then `ls data/raw` — why is
   the CSV still missing? Now run `dvc checkout`.
3. Explain to a friend in two sentences why `git clone` alone is not enough.

## 15. Git commit commands

```bash
git add .dvc/config
git commit -m "Configure local DVC remote storage"
# .dvc/config.local is ignored automatically - never commit it
```
