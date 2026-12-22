# Day 2 — Dataset Versioning and Rollback

**Estimated time:** 60–90 minutes
**Verified output:** [`verified-output/day2.log`](verified-output/day2.log)

## 1. Learning objectives

- Create dataset versions `data-v2` (15 rows) and `data-v3` (20 rows).
- Read `git diff` and `dvc diff` for a data change.
- Restore any historical dataset with `git switch --detach` + `dvc checkout`.
- Restore one file from an older version with `git restore --source`.
- Explain how commits, pointers, hashes and cache objects relate.

## 2. Beginner-friendly explanation

When the CSV changes, its MD5 hash changes. Running `dvc add` again:

- stores the new bytes in the cache under the **new** hash,
- **keeps** the old cache object (nothing is overwritten),
- updates the hash inside `employees.csv.dvc`.

So the only thing Git sees is a two-line change in a small text file. Each Git
commit therefore remembers *which hash* was current. To travel back in time:

1. `git switch --detach data-v1` → the old `.dvc` pointer comes back.
2. `dvc checkout` → DVC copies the matching bytes from the cache into the workspace.

**Git moves the pointer. DVC moves the data.** You always need both steps.

## 3. Real-world HR example

HR adds 5 new hires in February (v2) and 5 more in March (v3). In April a
data-quality bug is found in the March batch. The ML engineer instantly
restores the February dataset to retrain a safe model, while the March data
stays safely in the cache for later investigation.

## 4. Workflow diagram

```mermaid
flowchart LR
    subgraph Git commits
        c1["0bd5da5<br/>tag data-v1<br/>md5 2eec47d1..."]
        c2["2ebbb12<br/>tag data-v2<br/>md5 32139fdb..."]
        c3["5e0ba35<br/>tag data-v3<br/>md5 a88bbe39..."]
        c1 --> c2 --> c3
    end
    subgraph ".dvc/cache/files/md5"
        o1["2e/ec47d1... (10 rows)"]
        o2["32/139fdb... (15 rows)"]
        o3["a8/8bbe39... (20 rows)"]
    end
    c1 -.-> o1
    c2 -.-> o2
    c3 -.-> o3
```

## 5. Exact terminal commands

```bash
source .venv/bin/activate

# Version 2: 15 records
python -m src.generate_data --records 15 --output data/raw/employees.csv
dvc status                  # DVC notices the change
git status --short          # Git does NOT (the CSV is ignored)
dvc add data/raw/employees.csv
git diff                    # only the hash and size changed
dvc diff                    # DVC-level summary
git add data/raw/employees.csv.dvc
git commit -m "Update employee dataset to 15 records (data-v2)"
git tag -a data-v2 -m "Dataset v2: 15 synthetic employees"

# Version 3: 20 records
python -m src.generate_data --records 20 --output data/raw/employees.csv
dvc add data/raw/employees.csv
git add data/raw/employees.csv.dvc
git commit -m "Update employee dataset to 20 records (data-v3)"
git tag -a data-v3 -m "Dataset v3: 20 synthetic employees"

# Inspect history
git log --oneline --decorate
git tag -n
dvc diff data-v1 data-v3
git diff data-v1 data-v3 -- data/raw/employees.csv.dvc
find .dvc/cache -type f | sort

# Roll back the whole repository to data-v1
git switch --detach data-v1
dvc checkout
tail -n +2 data/raw/employees.csv | wc -l     # 10

# ...and to data-v2
git switch --detach data-v2 && dvc checkout
tail -n +2 data/raw/employees.csv | wc -l     # 15

# Return to the latest version
git switch main
dvc checkout
tail -n +2 data/raw/employees.csv | wc -l     # 20

# Roll back ONE file without moving HEAD
git restore --source=data-v1 data/raw/employees.csv.dvc
dvc checkout data/raw/employees.csv.dvc       # 10 rows
git restore data/raw/employees.csv.dvc        # undo
dvc checkout                                  # 20 rows again
```

## 6. File names and directory locations

| Path | Changes today? |
|---|---|
| `data/raw/employees.csv` | Yes — 10 → 15 → 20 rows (ignored by Git) |
| `data/raw/employees.csv.dvc` | Yes — new `md5` and `size` each version |
| `.dvc/cache/files/md5/32/139fdb67ea8140970c17b475f721f3` | New — v2 bytes |
| `.dvc/cache/files/md5/a8/8bbe391570c6183a6241c55cbb340a` | New — v3 bytes |

## 7. Complete source code

No new Python today. The generator from Day 1 is **prefix-stable**: every
employee consumes the same number of random draws, so the first 10 rows of
v2 and v3 are identical to v1. This is verified by the test below.

```python
def test_smaller_dataset_is_prefix_of_larger_dataset() -> None:
    """data-v1 (10 rows) must be the first 10 rows of data-v2 and data-v3."""
    small = generate_employees(10)
    large = generate_employees(20)
    pd.testing.assert_frame_equal(small, large.head(10))
```

## 8. Expected output

- `git status --short` prints nothing after regenerating the CSV — Git is
  blind to ignored files. `dvc status` reports `modified: data/raw/employees.csv`.
- `git diff` shows only the `md5` and `size` lines changing.
- After `git switch --detach data-v1 && dvc checkout` the file has 10 rows.

## 9. Actual verified output

```text
$ dvc status
data/raw/employees.csv.dvc:
	changed outs:
		modified:           data/raw/employees.csv

$ git status --short
(no output)

$ git diff
--- a/data/raw/employees.csv.dvc
+++ b/data/raw/employees.csv.dvc
@@ -1,5 +1,5 @@
 outs:
-- md5: 2eec47d1bf0878f7e561d1d7ed5ef5b3
-  size: 542
+- md5: 32139fdb67ea8140970c17b475f721f3
+  size: 743
   hash: md5
   path: employees.csv

$ dvc diff
Modified:
    data/raw/employees.csv

files summary: 1 modified

$ git log --oneline --decorate
5e0ba35 (HEAD -> main, tag: data-v3) Update employee dataset to 20 records (data-v3)
2ebbb12 (tag: data-v2) Update employee dataset to 15 records (data-v2)
0bd5da5 (tag: data-v1) Track initial employee dataset (data-v1, 10 records)
71d63b3 Initialize HRFlow Git and DVC project

$ find .dvc/cache -type f | sort
.dvc/cache/files/md5/2e/ec47d1bf0878f7e561d1d7ed5ef5b3
.dvc/cache/files/md5/32/139fdb67ea8140970c17b475f721f3
.dvc/cache/files/md5/a8/8bbe391570c6183a6241c55cbb340a

$ git switch --detach data-v1
HEAD is now at 0bd5da5 Track initial employee dataset (data-v1, 10 records)
$ dvc checkout
M       data/raw/employees.csv
$ tail -n +2 data/raw/employees.csv | wc -l
      10

$ git switch --detach data-v2 && dvc checkout && tail -n +2 data/raw/employees.csv | wc -l
M       data/raw/employees.csv
      15

$ git switch main
$ dvc checkout
M       data/raw/employees.csv
$ tail -n +2 data/raw/employees.csv | wc -l
      20
```

| Version | Rows verified | Leavers (`Yes`) |
|---|---:|---:|
| data-v1 | 10 | 4 |
| data-v2 | 15 | 6 |
| data-v3 | 20 | 8 |

## 10. Common errors and solutions

| Symptom | Cause | Fix |
|---|---|---|
| Rows did not change after `git switch` | Forgot `dvc checkout` | Always run `dvc checkout` after switching |
| `Checkout failed ... Is your cache up to date?` | The old version's bytes are not in the cache (e.g. fresh clone) | `dvc pull` (see Day 3) |
| `git switch` refuses: "local changes would be overwritten" | Uncommitted `.dvc` change | Commit it or `git restore` it first |
| "You are in 'detached HEAD' state" | Normal when switching to a tag | `git switch main` to return |

## 11. Git and DVC concepts

- **Tag** — a permanent, human-friendly name for a commit (`data-v2`). Annotated tags (`-a`) store author, date and message.
- **Detached HEAD** — you are viewing a commit directly, not a branch. Safe for reading; create a branch if you want to commit.
- **`git diff`** compares pointer files; **`dvc diff`** compares the data those pointers reference.
- **Immutable cache** — old versions are never overwritten, which is what makes rollback possible.

## 12. Interview questions and answers

1. **How do you restore last month's dataset?** `git switch --detach <tag>` then `dvc checkout`.
2. **Why does `git status` show nothing after the CSV changes?** DVC added the CSV to `.gitignore`. Use `dvc status` for data.
3. **What changes in Git when data changes?** Only the `md5` and `size` lines in the `.dvc` file.
4. **Can you restore a single file?** Yes: `git restore --source=<tag> file.dvc` then `dvc checkout file.dvc`.
5. **What is the difference between `git diff` and `dvc diff`?** `git diff` shows text changes in pointer files; `dvc diff` lists which tracked data files were added, modified or deleted between two revisions.

## 13. Daily summary to memorize

> "Each `dvc add` creates a new cache object named by the content hash and
> updates the pointer. Git commits and tags remember the pointer, so rolling
> back is two commands: `git switch --detach data-v1` restores the pointer and
> `dvc checkout` restores the bytes. I verified 10, 15 and 20 rows after each
> rollback."

## 14. Practice exercises

1. Run `git show data-v2:data/raw/employees.csv.dvc` — read a pointer without switching.
2. Create a lightweight tag `practice` on `data-v2`, check it out, then delete it with `git tag -d practice`.
3. Modify one salary by hand, run `dvc status`, then `dvc checkout` to undo it.
4. Compare `md5 -q data/raw/employees.csv` with the hash in the `.dvc` file after each checkout.

## 15. Git commit commands

```bash
git add data/raw/employees.csv.dvc
git commit -m "Update employee dataset to 15 records (data-v2)"
git tag -a data-v2 -m "Dataset v2: 15 synthetic employees"

git add data/raw/employees.csv.dvc
git commit -m "Update employee dataset to 20 records (data-v3)"
git tag -a data-v3 -m "Dataset v3: 20 synthetic employees"
```
