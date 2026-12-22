# DVC Cheatsheet (DVC 3.67)

## Setup and data tracking

| Command | Purpose |
|---|---|
| `dvc init` | Initialise DVC inside a Git repo |
| `dvc add PATH` | Track a file/folder; writes `PATH.dvc` |
| `dvc remove PATH.dvc` | Stop tracking (keeps cache) |
| `dvc status` | Workspace vs `.dvc` / `dvc.lock` |
| `dvc data status --granular` | Git-style view of data changes |
| `dvc diff [A] [B]` | Which tracked files changed between revisions |
| `dvc checkout [TARGET]` | Make workspace match the pointers |
| `dvc cache dir` | Show cache location |
| `dvc doctor` | Version, platform, supported link types |

## Remotes

| Command | Purpose |
|---|---|
| `dvc remote add -d localstorage ~/dvc-storage/hrflow` | Add default remote (`.dvc/config`) |
| `dvc remote add --local NAME PATH` | Machine-only remote (`.dvc/config.local`) |
| `dvc remote list` | List remotes |
| `dvc remote remove NAME` | Remove a remote |
| `dvc push [-r NAME]` | Cache → remote |
| `dvc fetch [-r NAME] [--all-tags]` | Remote → cache |
| `dvc pull [-r NAME] [TARGET]` | Remote → cache → workspace |
| `dvc status -c [-r NAME]` | Cache vs remote |

## Pipelines

| Command | Purpose |
|---|---|
| `dvc stage add -n NAME -d DEP -o OUT -p PARAM -M METRIC CMD` | Add a stage to `dvc.yaml` |
| `dvc repro` | Run changed stages |
| `dvc repro --force` | Run all stages |
| `dvc repro STAGE` | Run one stage and its upstream |
| `dvc dag` / `dvc dag --md` | Show the pipeline graph |

## Params and metrics

| Command | Purpose |
|---|---|
| `dvc params diff [REV]` | Param changes vs HEAD or REV |
| `dvc metrics show` | Current metrics |
| `dvc metrics diff [REV]` | Metric changes vs HEAD or REV |

## Experiments

| Command | Purpose |
|---|---|
| `dvc exp run --temp -n NAME -S train.max_depth=10` | Isolated experiment |
| `dvc exp show [--md] [--all-commits]` | Compare table |
| `dvc exp list [--all-commits]` | List experiments |
| `dvc exp diff A B` | Compare two experiments |
| `dvc exp apply NAME` | Bring experiment into workspace |
| `dvc exp branch NAME BRANCH` | Promote to a Git branch |
| `dvc exp push GIT_REMOTE NAME...` | Share experiments |
| `dvc exp pull GIT_REMOTE NAME...` | Get shared experiments |
| `dvc exp remove NAME` | Delete an experiment |

## Garbage collection (destructive — dry-run first)

| Command | Keeps |
|---|---|
| `dvc gc -w --dry` | Workspace only (deletes history!) |
| `dvc gc -T -a --all-experiments --dry` | Tags, branch tips, experiments |
| `dvc gc -A --dry` | Every commit |
| `... -c` | Also deletes from the remote — **irreversible** |

## The two-step rule

```text
Git moves the pointer   ->  git switch / git restore / git pull
DVC moves the bytes     ->  dvc checkout / dvc pull
```
