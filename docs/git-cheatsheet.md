# Git Cheatsheet (HRFlow edition)

## Setup

| Command | Purpose |
|---|---|
| `git config --global user.name "Name"` | Set author name |
| `git config --global user.email "you@example.com"` | Set author email |
| `git init -b main` | Create a repository with branch `main` |
| `git clone URL [DIR]` | Copy a repository |

## Everyday

| Command | Purpose |
|---|---|
| `git status` / `git status --short` | What changed |
| `git add FILE` / `git add .` | Stage changes |
| `git commit -m "msg"` | Save a version |
| `git diff` | Unstaged changes |
| `git diff --staged` | Staged changes |
| `git diff A B -- FILE` | Compare one file between revisions |
| `git log --oneline --decorate --graph --all` | History with branches and tags |
| `git show REV:PATH` | Print a file as it was at REV |
| `git ls-files` | Files tracked by Git |
| `git check-ignore -v PATH` | Why a file is ignored |

## Undo

| Command | Purpose |
|---|---|
| `git restore FILE` | Discard workspace changes |
| `git restore --staged FILE` | Unstage |
| `git restore --source=TAG FILE` | Bring a file back from TAG |
| `git revert COMMIT` | New commit that undoes COMMIT (safe for shared history) |
| `git stash` / `git stash pop` | Park and restore changes |

## Branches

| Command | Purpose |
|---|---|
| `git switch -c feature/improve-model` | Create and switch |
| `git switch main` | Switch branch |
| `git switch --detach model-v1` | View a tag/commit (detached HEAD) |
| `git merge --no-ff BRANCH -m "msg"` | Merge with a merge commit |
| `git branch -a` | List local and remote branches |
| `git branch -d BRANCH` | Delete merged branch |

## Tags

| Command | Purpose |
|---|---|
| `git tag -a data-v1 -m "msg"` | Annotated tag |
| `git tag -n` | List tags with messages |
| `git push REMOTE --tags` | Push all tags |
| `git tag -d NAME` | Delete a local tag |

## Remotes

| Command | Purpose |
|---|---|
| `git init --bare ~/git-storage/hrflow-mlops-git-dvc.git` | Create a local "server" repo |
| `git remote add localbare PATH` | Register a remote |
| `git remote -v` | List remotes |
| `git push REMOTE BRANCH` | Upload commits |
| `git push -u origin main` | Push and set upstream |
| `git fetch --prune REMOTE` | Download refs, drop deleted ones |
| `git pull` | Fetch + merge |
| `git ls-remote REMOTE` | List refs on a remote (incl. `refs/exps`) |

## After every Git move in a DVC project

```bash
git switch <branch-or-tag>
dvc checkout          # make data/models match dvc.lock and *.dvc
```
