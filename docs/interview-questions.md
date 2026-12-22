# Git & DVC Interview Questions

75 questions (25 beginner, 25 intermediate, 25 advanced) plus 20 troubleshooting
scenarios. Each question has: **Explain** (simple explanation), **HRFlow**
(practical example from this project), **Cmd** (relevant command) and
**Say** (short spoken answer).

---

## Beginner (1–25)

### B1. What is Git?
- **Explain:** A distributed version control system that records snapshots of files over time.
- **HRFlow:** Every change to `src/train.py` and `params.yaml` is a commit.
- **Cmd:** `git log --oneline`
- **Say:** "Git tracks the history of source code so I can see, compare and restore any version."

### B2. What is DVC?
- **Explain:** Data Version Control — versions large data and models next to Git using hash pointers.
- **HRFlow:** `employees.csv` (5,000 rows) and `attrition_model.pkl` are tracked by DVC.
- **Cmd:** `dvc add data/raw/employees.csv`
- **Say:** "DVC gives data and models the same versioning Git gives code, without storing big files in Git."

### B3. Why not store datasets in Git?
- **Explain:** Git keeps every version forever and every clone downloads all of them; binary diffs are useless.
- **HRFlow:** 4 dataset versions + 3 models would bloat the repo; DVC keeps Git to text only.
- **Cmd:** `git ls-files | grep csv` (only `.dvc` files)
- **Say:** "Large binaries make Git slow and huge; DVC stores them outside Git and commits a pointer."

### B4. What does `git init` create?
- **Explain:** The `.git/` directory holding history, branches and config.
- **HRFlow:** First command of Day 1.
- **Cmd:** `git init -b main`
- **Say:** "It creates an empty repository in `.git`."

### B5. What does `dvc init` create?
- **Explain:** `.dvc/` (config, cache location), `.dvc/.gitignore` and `.dvcignore`.
- **HRFlow:** Run right after `git init`.
- **Cmd:** `dvc init`
- **Say:** "It turns a Git repo into a DVC repo by adding DVC's config and ignore files."

### B6. What is a `.dvc` file?
- **Explain:** A small YAML pointer with the md5, size and path of tracked data.
- **HRFlow:** `employees.csv.dvc` at data-v1 contains `md5: 2eec47d1bf0878f7e561d1d7ed5ef5b3`.
- **Cmd:** `cat data/raw/employees.csv.dvc`
- **Say:** "It's the Git-tracked fingerprint of a data file."

### B7. What happens when you run `dvc add`?
- **Explain:** Hash, move to cache, link back, write `.dvc`, add file to `.gitignore`.
- **HRFlow:** Created `data/raw/.gitignore` with `/employees.csv`.
- **Cmd:** `dvc add data/raw/employees.csv`
- **Say:** "DVC hashes the file, caches it, writes a pointer and git-ignores the original."

### B8. `git add` vs `dvc add`?
- **Explain:** `git add` stages for a commit; `dvc add` starts DVC tracking.
- **HRFlow:** `dvc add employees.csv` then `git add employees.csv.dvc`.
- **Cmd:** both, in that order
- **Say:** "dvc add tracks the data; git add stages the pointer DVC created."

### B9. What is the DVC cache?
- **Explain:** A local content-addressable store of every data version.
- **HRFlow:** `.dvc/cache/files/md5/2e/ec47d1...` is data-v1.
- **Cmd:** `dvc cache dir`
- **Say:** "It's DVC's local store where files are named by their hash."

### B10. What is a content hash?
- **Explain:** A fingerprint computed from file bytes; same bytes → same hash.
- **HRFlow:** data-v4 is always `57e948be...` because generation is seeded.
- **Cmd:** `md5 -q data/raw/employees.csv`
- **Say:** "It identifies content, not names, so any change produces a new hash."

### B11. What does `git status` show?
- **Explain:** Modified, staged and untracked files.
- **HRFlow:** After changing the CSV it shows nothing — the CSV is ignored.
- **Cmd:** `git status --short`
- **Say:** "Working-tree changes Git knows about."

### B12. What does `dvc status` show?
- **Explain:** Differences between workspace data and `.dvc`/`dvc.lock`.
- **HRFlow:** Reported `modified: data/raw/employees.csv` on Day 2.
- **Cmd:** `dvc status`
- **Say:** "Whether data and pipeline outputs match what's recorded."

### B13. What is a commit?
- **Explain:** A snapshot with message, author and parent.
- **HRFlow:** `0bd5da5 Track initial employee dataset (data-v1, 10 records)`.
- **Cmd:** `git commit -m "..."`
- **Say:** "A saved, named point in history."

### B14. What is a Git tag?
- **Explain:** A permanent name for a commit.
- **HRFlow:** `data-v1..v4`, `model-v1..v3`.
- **Cmd:** `git tag -a model-v1 -m "Baseline"`
- **Say:** "Tags mark releases like dataset or model versions."

### B15. How do you see history?
- **Explain:** `git log` lists commits.
- **HRFlow:** `git log --oneline --graph --decorate --all` shows the feature branch merge.
- **Cmd:** as above
- **Say:** "git log, usually with oneline and graph."

### B16. What is `.gitignore`?
- **Explain:** Patterns Git should not track.
- **HRFlow:** Root ignores `.venv/`, `.env`; DVC adds `data/raw/.gitignore`.
- **Cmd:** `git check-ignore -v data/raw/employees.csv`
- **Say:** "It keeps generated, secret or large files out of Git."

### B17. What is `.dvcignore`?
- **Explain:** Paths DVC should skip when scanning.
- **HRFlow:** Created by `dvc init`; empty here.
- **Cmd:** `cat .dvcignore`
- **Say:** "Like .gitignore, but for DVC."

### B18. What is a virtual environment and why use it?
- **Explain:** An isolated Python install per project.
- **HRFlow:** `.venv` with pinned DVC 3.67.1, scikit-learn 1.10.0.
- **Cmd:** `python3.12 -m venv .venv && source .venv/bin/activate`
- **Say:** "It keeps dependencies isolated and reproducible."

### B19. How do you list Git-tracked files?
- **Explain:** `git ls-files`.
- **HRFlow:** Shows `employees.csv.dvc` but not `employees.csv`.
- **Cmd:** `git ls-files`
- **Say:** "git ls-files — useful to prove data isn't in Git."

### B20. What is a branch?
- **Explain:** A movable pointer to a line of commits.
- **HRFlow:** `feature/improve-model` for candidates.
- **Cmd:** `git switch -c feature/improve-model`
- **Say:** "An isolated line of development."

### B21. What is `dvc checkout`?
- **Explain:** Updates workspace data to match current pointers.
- **HRFlow:** After `git switch --detach data-v1`, it restored 10 rows.
- **Cmd:** `dvc checkout`
- **Say:** "It syncs data files to whatever the Git commit points to."

### B22. Can DVC work without the cloud?
- **Explain:** Yes; local folders work as remotes.
- **HRFlow:** Remote is `~/dvc-storage/hrflow`.
- **Cmd:** `dvc remote add -d localstorage ~/dvc-storage/hrflow`
- **Say:** "Yes, any filesystem path can be a remote."

### B23. Does `git push` upload data?
- **Explain:** No, only commits (pointers).
- **HRFlow:** GitHub has `employees.csv.dvc`, not the CSV.
- **Cmd:** `dvc push` for data
- **Say:** "No — git push sends pointers; dvc push sends data."

### B24. What is `params.yaml`?
- **Explain:** Central file of tunable parameters read by stages.
- **HRFlow:** `train.n_estimators`, `train.class_weight`, etc.
- **Cmd:** `dvc params diff`
- **Say:** "It holds hyperparameters DVC tracks as dependencies."

### B25. What is `metrics.json`?
- **Explain:** Evaluation results declared as DVC metrics.
- **HRFlow:** model-v3 test F1 = 0.5626.
- **Cmd:** `dvc metrics show`
- **Say:** "Small JSON of results that DVC can compare across commits."

---

## Intermediate (26–50)

### I26. How do you restore an old dataset version?
- **Explain:** Restore the pointer with Git, then the bytes with DVC.
- **HRFlow:** data-v1 → 10 rows verified.
- **Cmd:** `git switch --detach data-v1 && dvc checkout`
- **Say:** "Git checkout of the tag, then dvc checkout."

### I27. How do you restore just one file?
- **Explain:** Restore its `.dvc` file from another revision.
- **HRFlow:** Restored data-v1 CSV while staying on main.
- **Cmd:** `git restore --source=data-v1 data/raw/employees.csv.dvc && dvc checkout data/raw/employees.csv.dvc`
- **Say:** "git restore the pointer from that revision, then dvc checkout that target."

### I28. `git diff` vs `dvc diff`?
- **Explain:** Text diff of pointers vs list of changed data files.
- **HRFlow:** `git diff` showed md5 2eec→3213; `dvc diff` said "1 modified".
- **Cmd:** `dvc diff data-v1 data-v3`
- **Say:** "git diff shows the hash change; dvc diff shows which data changed."

### I29. What is a DVC remote?
- **Explain:** Off-machine copy of the cache.
- **HRFlow:** `localstorage` → `~/dvc-storage/hrflow`.
- **Cmd:** `dvc remote list`
- **Say:** "Shared storage for DVC objects, like a Git remote for data."

### I30. `dvc push` / `fetch` / `pull`?
- **Explain:** upload / download to cache / download + checkout.
- **HRFlow:** Developer B ran `dvc pull` after cloning.
- **Cmd:** `dvc pull`
- **Say:** "Push uploads, fetch fills the cache, pull also updates the workspace."

### I31. What does `dvc status -c` tell you?
- **Explain:** Cache vs remote differences.
- **HRFlow:** "Cache and remote 'localstorage' are in sync."
- **Cmd:** `dvc status -c`
- **Say:** "Whether everything is backed up to the remote."

### I32. `.dvc/config` vs `.dvc/config.local`?
- **Explain:** Shared (Git) vs machine-only (ignored).
- **HRFlow:** `config.local` fixed fetching tags made before the remote existed.
- **Cmd:** `dvc remote add --local NAME PATH`
- **Say:** "config is committed; config.local is for per-machine settings and secrets."

### I33. What is a DVC pipeline?
- **Explain:** Stages with deps/outs forming a DAG in `dvc.yaml`.
- **HRFlow:** preprocess → train → evaluate.
- **Cmd:** `dvc dag`
- **Say:** "A declared graph of commands and their inputs and outputs."

### I34. How do you add a stage?
- **Explain:** `dvc stage add` writes to `dvc.yaml`.
- **HRFlow:** `dvc stage add -n train -p train -d src/train.py -d data/processed/train.csv -o models/attrition_model.pkl -M cv_metrics.json python -m src.train`
- **Cmd:** as above
- **Say:** "dvc stage add with name, deps, params, outs and the command."

### I35. `dvc.yaml` vs `dvc.lock`?
- **Explain:** Recipe vs recorded hashes of the last run.
- **HRFlow:** `dvc.lock` pins model md5 `ad6dc2e7...` at model-v3.
- **Cmd:** `cat dvc.lock`
- **Say:** "yaml says what to run; lock records exactly what was used and produced."

### I36. What does `dvc repro` do?
- **Explain:** Runs only stages whose deps/params changed.
- **HRFlow:** Changing `n_estimators` skipped preprocess.
- **Cmd:** `dvc repro`
- **Say:** "Incremental, dependency-aware pipeline execution."

### I37. When use `dvc repro --force`?
- **Explain:** Rerun everything regardless of the lock.
- **HRFlow:** Used to prove determinism.
- **Cmd:** `dvc repro --force`
- **Say:** "To force a full rerun, e.g. reproducibility checks."

### I38. Outs vs metrics with `cache: false`?
- **Explain:** Outs go to DVC cache; uncached metrics stay in Git.
- **HRFlow:** `metrics.json` committed; model cached.
- **Cmd:** `-M metrics.json`
- **Say:** "Small metrics live in Git so they diff across commits."

### I39. How do you compare metrics between commits?
- **Explain:** `dvc metrics diff REV`.
- **HRFlow:** model-v2 → v3: F1 +0.151.
- **Cmd:** `dvc metrics diff model-v2`
- **Say:** "dvc metrics diff against a branch or tag."

### I40. How do you compare parameters?
- **Explain:** `dvc params diff REV`.
- **HRFlow:** class_weight `-` → `balanced`.
- **Cmd:** `dvc params diff main`
- **Say:** "dvc params diff."

### I41. What is a DVC experiment?
- **Explain:** A tracked pipeline run saved as a hidden Git ref.
- **HRFlow:** rf-small, rf-medium, rf-large.
- **Cmd:** `dvc exp run --temp -n rf-large -S train.n_estimators=200 -S train.max_depth=10`
- **Say:** "A lightweight versioned run without creating branches."

### I42. What does `-S` do?
- **Explain:** Overrides a param for one run.
- **HRFlow:** `-S train.max_depth=3`.
- **Cmd:** as above
- **Say:** "Sets parameters on the command line for that experiment."

### I43. What does `--temp` do?
- **Explain:** Runs in a temporary directory.
- **HRFlow:** Workspace stayed on baseline params during experiments.
- **Cmd:** `dvc exp run --temp ...`
- **Say:** "Isolates the run from my working directory."

### I44. How do you compare experiments?
- **Explain:** Table or pairwise diff.
- **HRFlow:** rf-large cv_f1 0.4326 vs rf-medium 0.2324.
- **Cmd:** `dvc exp show`, `dvc exp diff rf-medium rf-large`
- **Say:** "exp show for a table, exp diff for two."

### I45. How do you promote an experiment?
- **Explain:** Apply, commit, tag.
- **HRFlow:** rf-large → model-v2.
- **Cmd:** `dvc exp apply rf-large && git commit -am "..." && git tag model-v2`
- **Say:** "dvc exp apply, then commit params, lock and metrics."

### I46. How do branches version models?
- **Explain:** Each branch has its own `dvc.lock`.
- **HRFlow:** feature branch model md5 `ad6dc2e7`, main `2ef93661` before merge.
- **Cmd:** `git switch main && dvc checkout`
- **Say:** "The lock file in each branch points to that branch's model."

### I47. How do you roll back a model?
- **Explain:** Check out the tag, then data.
- **HRFlow:** model-v1 prediction 0.6345 restored.
- **Cmd:** `git switch --detach model-v1 && dvc checkout`
- **Say:** "Checkout the model tag and run dvc checkout."

### I48. How does a new teammate start?
- **Explain:** Clone, install, pull.
- **HRFlow:** Developer C: `dvc pull` → 4 files.
- **Cmd:** `git clone ... && pip install -r requirements.txt && dvc pull`
- **Say:** "Clone, install pinned deps, dvc pull."

### I49. Why commit `dvc.lock`?
- **Explain:** It binds exact data/model hashes to the commit.
- **HRFlow:** Enables `predict.py` to verify the model hash.
- **Cmd:** `git add dvc.lock`
- **Say:** "Without it you can't reproduce or restore the exact outputs."

### I50. Git remote vs DVC remote?
- **Explain:** Commits vs data objects.
- **HRFlow:** `localbare`/GitHub vs `~/dvc-storage/hrflow`.
- **Cmd:** `git remote -v`, `dvc remote list`
- **Say:** "Git remotes store history; DVC remotes store data."

---

## Advanced (51–75)

### A51. Explain content-addressable storage.
- **Explain:** Objects are stored under their hash; path = `md5[:2]/md5[2:]`.
- **HRFlow:** `files/md5/57/e948befe282cf1555ef5c8d67d6db5`.
- **Cmd:** `find .dvc/cache/files -type f`
- **Say:** "The name is derived from content, which gives dedup and integrity for free."

### A52. How does deduplication work?
- **Explain:** Same content → same hash → stored once.
- **HRFlow:** `employees_copy.csv` shared one cache object.
- **Cmd:** `dvc add data/raw/employees_copy.csv`
- **Say:** "Identical files map to one object, so copies cost nothing."

### A53. What are cache link types?
- **Explain:** reflink, hardlink, symlink, copy.
- **HRFlow:** APFS supports reflink (`dvc doctor`).
- **Cmd:** `dvc config cache.type reflink,copy`
- **Say:** "How DVC materialises cache files into the workspace; reflink is best on APFS."

### A54. Why are cache files read-only?
- **Explain:** Editing would corrupt a hash-named object.
- **HRFlow:** `-r--r--r--` on cache objects.
- **Cmd:** `ls -la .dvc/cache/files/md5/57/`
- **Say:** "To protect cache integrity, especially with hard or sym links."

### A55. What is the run-cache?
- **Explain:** Stores outputs keyed by (cmd, deps, params).
- **HRFlow:** Reverting `n_estimators` → "Stage 'train' is cached - skipping run".
- **Cmd:** `dvc repro`, `dvc push --run-cache`
- **Say:** "DVC remembers past runs and restores outputs instead of recomputing."

### A56. How does DVC detect a changed dependency?
- **Explain:** Compares current md5 / param values with `dvc.lock`.
- **HRFlow:** `params.yaml: modified: train`.
- **Cmd:** `dvc status`
- **Say:** "Hash comparison against the lock file."

### A57. Why did a downstream stage not rerun after upstream reran?
- **Explain:** If upstream output hash is unchanged, downstream deps are unchanged.
- **HRFlow:** After redoing data-v4, preprocess reran but train was skipped — identical train.csv.
- **Cmd:** `dvc repro`
- **Say:** "DVC compares content, not timestamps, so identical outputs stop propagation."

### A58. Where are experiments stored?
- **Explain:** `refs/exps/<baseline-sha>/<name>`.
- **HRFlow:** `refs/exps/f2/1e024e.../rf-large`.
- **Cmd:** `git ls-remote localbare | grep exps`
- **Say:** "Custom Git refs, so they don't clutter branches."

### A59. How do you share experiments?
- **Explain:** Push/pull exp refs and their objects.
- **HRFlow:** Developer C pulled all three.
- **Cmd:** `dvc exp push localbare rf-large`, `dvc exp pull origin rf-large`
- **Say:** "dvc exp push to a Git remote; it also pushes the data to the DVC remote."

### A60. Why is `dvc exp list` sometimes empty?
- **Explain:** It lists experiments of HEAD's baseline only.
- **HRFlow:** Experiments are on model-v1, HEAD is model-v3.
- **Cmd:** `dvc exp list --all-commits`
- **Say:** "Experiments are tied to their baseline commit."

### A61. How do you avoid test-set leakage in model selection?
- **Explain:** Select on CV/validation, report on test.
- **HRFlow:** `cv_metrics.json` for selection; `metrics.json` for final check.
- **Cmd:** `dvc exp show`
- **Say:** "I chose by cross-validated F1 and only used the test set as confirmation."

### A62. How do you prevent preprocessing leakage?
- **Explain:** Fit imputers/encoders on train only.
- **HRFlow:** `ColumnTransformer` inside the sklearn `Pipeline`.
- **Cmd:** see `src/train.py`
- **Say:** "Learned transforms live inside the model pipeline after the split."

### A63. How do you decide model promotion?
- **Explain:** Pre-agreed, scripted criteria.
- **HRFlow:** CV F1 +0.02, AUC drop ≤ 0.01; candidate A rejected.
- **Cmd:** `python scripts/check_promotion.py main`
- **Say:** "Criteria fixed before training, checked automatically."

### A64. How do you resolve a `dvc.lock` merge conflict?
- **Explain:** Resolve inputs, regenerate.
- **HRFlow:** If two branches retrain, merge params then `dvc repro`.
- **Cmd:** `git checkout --theirs dvc.lock && dvc repro`
- **Say:** "Never hand-edit hashes; regenerate with repro."

### A65. How do you safely load a pickled model?
- **Explain:** Pickles execute code; verify provenance first.
- **HRFlow:** `predict.py` checks md5 against `dvc.lock`.
- **Cmd:** `python -m src.predict`
- **Say:** "I only load model files whose hash matches the lock file."

### A66. What does `dvc gc` do and how do you use it safely?
- **Explain:** Removes unreferenced cache objects.
- **HRFlow:** `-w --dry` would delete data-v1/v2; with tags it's 15 intermediates.
- **Cmd:** `dvc gc -T -a --all-experiments --dry`
- **Say:** "Dry-run first with keep flags for tags, branches and experiments."

### A67. Why is `dvc gc -c` dangerous?
- **Explain:** Deletes from the remote too.
- **HRFlow:** Would erase the team's only copy.
- **Cmd:** (don't) `dvc gc -c`
- **Say:** "It's irreversible for everyone using the remote."

### A68. Why did `dvc push --all-tags` skip old tags?
- **Explain:** Each revision is read with its own config; old tags had no remote.
- **HRFlow:** data-v1..v3 skipped; fixed with config.local + per-tag push.
- **Cmd:** `git switch --detach data-v1 && dvc push -r localstorage`
- **Say:** "Configure the remote before tagging; old commits don't know about it."

### A69. How do you prove reproducibility?
- **Explain:** Fresh clone, pinned deps, pull, force repro, diff lock.
- **HRFlow:** `git diff dvc.lock` empty after `dvc repro --force` in a GitHub clone.
- **Cmd:** `dvc repro --force && git status --short`
- **Say:** "Identical hashes in a clean environment."

### A70. What breaks reproducibility?
- **Explain:** Unpinned deps, unseeded randomness, hidden inputs, timestamps.
- **HRFlow:** Seeds 35 (data) and 42 (split/model); exact pins.
- **Cmd:** `pip freeze`
- **Say:** "Pin versions, seed everything, declare every input."

### A71. What does `dvc install` do?
- **Explain:** Git hooks that auto-run `dvc checkout`, etc.
- **HRFlow:** Removes the "forgot dvc checkout" class of bugs.
- **Cmd:** `dvc install`
- **Say:** "It wires DVC into Git hooks."

### A72. How would you move the remote to S3 later?
- **Explain:** Add a new remote, push all, switch default.
- **HRFlow:** `dvc remote add -d s3store s3://bucket/hrflow` + `pip install dvc[s3]`.
- **Cmd:** `dvc push -r s3store`
- **Say:** "Only config changes; the pointers stay the same."

### A73. How does DVC handle directories?
- **Explain:** A `.dir` manifest object listing file hashes.
- **HRFlow:** Could track `data/raw/` as a folder.
- **Cmd:** `dvc add data/raw`
- **Say:** "It hashes each file and stores a JSON manifest with its own hash."

### A74. Why use `--no-ff` for promotion merges?
- **Explain:** Keeps an explicit merge commit.
- **HRFlow:** `f4bce0a` tagged model-v3.
- **Cmd:** `git merge --no-ff feature/improve-model`
- **Say:** "So the promotion is a visible, revertible event."

### A75. How would you integrate this with CI?
- **Explain:** CI runs `dvc pull`, `dvc repro`, tests, and posts `dvc metrics diff`.
- **HRFlow:** `scripts/verify_project.sh` is the local equivalent.
- **Cmd:** `bash scripts/verify_project.sh`
- **Say:** "CI pulls data, reproduces, tests and reports metric diffs on each PR."

---

## 20 Troubleshooting Scenarios

1. **A teammate cloned the repo and `data/raw/employees.csv` is missing.** — Expected. Run `dvc pull`. Git only has the pointer.
2. **`dvc pull` says "Missing cache files".** — The author never ran `dvc push`. Ask them to push; verify with `dvc status -c`.
3. **You switched to `model-v1` but predictions are unchanged.** — Run `dvc checkout`; consider `dvc install` hooks.
4. **`dvc push --all-tags` reports "up to date" but old versions are missing from the remote.** — Tags predate the remote config. Add remote to `config.local` and push per tag (this project, Day 3).
5. **`dvc repro` reruns training every time.** — Output not deterministic or a dep changes each run; seed randomness, remove timestamps.
6. **`dvc stage add` errors that the raw CSV is already an output.** — It's owned by `employees.csv.dvc`; use it as `-d` only.
7. **Merge conflict in `dvc.lock`.** — Resolve `params.yaml`/code, run `dvc repro`, commit the regenerated lock.
8. **Disk is full because of `.dvc/cache`.** — `dvc gc -T -a --all-experiments --dry`, review, ensure remote has everything (`dvc status -c`), then decide.
9. **Someone ran `dvc gc -w` and data-v1 is gone locally.** — `git switch --detach data-v1 && dvc pull -r localstorage`; the remote still has it.
10. **`predict.py` refuses to load the model.** — Hash mismatch with `dvc.lock`; run `dvc checkout`. Never bypass the check.
11. **`git status` is clean but results changed.** — Data changed; check `dvc status` and `dvc diff`.
12. **`dvc exp apply` fails with uncommitted changes.** — Commit or stash first.
13. **`dvc exp list` is empty after merging.** — Use `--all-commits`; experiments are tied to their baseline.
14. **A metric shows `-` in `dvc metrics diff`.** — The metric file didn't exist at the compared revision (e.g. before the pipeline was committed).
15. **Accuracy improved but HR says the model is worse.** — Check recall/F1 on leavers; imbalanced data makes accuracy misleading (model-v1: 82% accuracy, 9.9% recall).
16. **A teammate's `dvc pull` fails but yours works.** — The remote is a path on your machine; move to shared storage.
17. **Credentials were committed in `.dvc/config`.** — Rotate them, remove from history, and use `config.local` or env vars.
18. **`ModuleNotFoundError: src` inside `dvc repro`.** — Use `python -m src.train` and run from the project root.
19. **A CSV was accidentally committed to Git before `dvc add`.** — `git rm --cached file`, commit, then `dvc add`; rewrite history only if it's sensitive and unshared.
20. **New candidate looks better on the test set but fails CV criteria.** — Don't promote; selecting on the test set is leakage. Document the rejection (Candidate A).
