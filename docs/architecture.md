# Architecture

This page shows how the pieces of HRFlow MLOps fit together. Every diagram is
written in [Mermaid](https://mermaid.js.org/), which GitHub renders
automatically.

## 1. Complete system architecture

```mermaid
flowchart TB
    dev["Developer<br/>VS Code + Terminal<br/>macOS Apple Silicon"]

    subgraph repo["hrflow-mlops-git-dvc (working directory)"]
        code["Source code<br/>src/*.py, tests/, scripts/"]
        meta["Metadata<br/>*.dvc, dvc.yaml, dvc.lock,<br/>params.yaml, metrics JSON"]
        data["Large artifacts<br/>employees.csv, train/test.csv,<br/>attrition_model.pkl"]
        cache[(".dvc/cache<br/>content-addressable")]
    end

    subgraph remotes["Remotes"]
        gh[("GitHub<br/>code + metadata")]
        bare[("~/git-storage/...git<br/>local bare Git repo")]
        dvcremote[("~/dvc-storage/hrflow<br/>DVC remote: artifacts")]
    end

    dev --> code
    dev --> meta
    code -- "git commit / push" --> gh
    meta -- "git commit / push" --> gh
    meta -- "git push" --> bare
    data -- "dvc add / dvc repro" --> cache
    cache -- "dvc push" --> dvcremote
    dvcremote -- "dvc pull / fetch" --> cache
    cache -- "dvc checkout" --> data
```

## 2. Git versus DVC

```mermaid
flowchart LR
    subgraph git["Git tracks (small text)"]
        g1["src/*.py"]
        g2["params.yaml"]
        g3["dvc.yaml"]
        g4["dvc.lock"]
        g5["employees.csv.dvc<br/>(md5 pointer)"]
        g6["metrics.json<br/>cv_metrics.json"]
    end
    subgraph dvc["DVC tracks (large / binary)"]
        d1["data/raw/employees.csv"]
        d2["data/processed/train.csv<br/>data/processed/test.csv"]
        d3["models/attrition_model.pkl"]
    end
    g5 -. "md5 identifies" .-> d1
    g4 -. "md5 identifies" .-> d2
    g4 -. "md5 identifies" .-> d3
```

**Rule of thumb:** Git stores *which* version you want (a hash). DVC stores
*the bytes* of that version.

## 3. DVC cache and remote storage

```mermaid
flowchart LR
    ws["Workspace<br/>data/raw/employees.csv"]
    cache[(".dvc/cache/files/md5/57/<br/>e948befe282cf1555ef5c8d67d6db5")]
    remote[("~/dvc-storage/hrflow/files/md5/57/<br/>e948befe282cf1555ef5c8d67d6db5")]
    ptr["employees.csv.dvc<br/>md5: 57e948be...6db5"]

    ws -- "dvc add (hash + copy/reflink)" --> cache
    cache -- "dvc checkout" --> ws
    cache -- "dvc push" --> remote
    remote -- "dvc fetch" --> cache
    remote -- "dvc pull = fetch + checkout" --> ws
    ptr -. "points to" .-> cache
```

The hash shown is the real md5 of the 5,000-row dataset (`data-v4`).

## 4. Dataset versioning

```mermaid
gitGraph
    commit id: "Initialize project"
    commit id: "10 records" tag: "data-v1"
    commit id: "15 records" tag: "data-v2"
    commit id: "20 records" tag: "data-v3"
    commit id: "Configure remote"
    commit id: "Fix int format"
    commit id: "5,000 records" tag: "data-v4"
```

| Tag | Records | md5 of `employees.csv` | Size |
|---|---:|---|---:|
| data-v1 | 10 | `2eec47d1bf0878f7e561d1d7ed5ef5b3` | 542 B |
| data-v2 | 15 | `32139fdb67ea8140970c17b475f721f3` | 743 B |
| data-v3 | 20 | `a88bbe391570c6183a6241c55cbb340a` | 956 B |
| data-v4 | 5,000 | `57e948befe282cf1555ef5c8d67d6db5` | 211,037 B |

## 5. ML pipeline (`dvc.yaml`)

```mermaid
flowchart TD
    raw["data/raw/employees.csv<br/>(tracked by employees.csv.dvc)"]
    pre["preprocess<br/>python -m src.preprocess"]
    tr["data/processed/train.csv"]
    te["data/processed/test.csv"]
    train["train<br/>python -m src.train"]
    model["models/attrition_model.pkl"]
    cv["cv_metrics.json"]
    ev["evaluate<br/>python -m src.evaluate"]
    met["metrics.json"]
    p1["params.yaml: preprocess.*"] -.-> pre
    p2["params.yaml: train"] -.-> train

    raw --> pre --> tr & te
    tr --> train --> model & cv
    te --> ev
    model --> ev --> met
```

## 6. Experiment lifecycle

```mermaid
flowchart LR
    base["Baseline commit<br/>model-v1"] --> run["dvc exp run --temp -n NAME -S param=value"]
    run --> e1["rf-small"]
    run --> e2["rf-medium"]
    run --> e3["rf-large"]
    e1 & e2 & e3 --> show["dvc exp show / dvc exp diff<br/>compare CV metrics"]
    show --> pick{"Best CV F1?"}
    pick -- "rf-large" --> apply["dvc exp apply rf-large"]
    apply --> commit["git commit + git tag model-v2"]
    commit --> share["dvc exp push / dvc push"]
```

## 7. Model versioning

```mermaid
gitGraph
    commit id: "data-v4" tag: "data-v4"
    commit id: "Baseline RF 100/5" tag: "model-v1"
    commit id: "Apply rf-large 200/10" tag: "model-v2"
    branch feature/improve-model
    commit id: "Candidate A (rejected)"
    commit id: "Candidate B balanced"
    checkout main
    merge feature/improve-model id: "Promote candidate B" tag: "model-v3"
```

## 8. Team collaboration

```mermaid
sequenceDiagram
    participant A as Developer A
    participant G as Git remote (bare repo / GitHub)
    participant R as DVC remote (~/dvc-storage/hrflow)
    participant B as Developer B

    A->>A: dvc repro, git commit
    A->>R: dvc push (data + model bytes)
    A->>G: git push (code + .dvc + dvc.lock)
    B->>G: git clone / git pull
    Note over B: Pointers only, no data yet
    B->>R: dvc pull
    R-->>B: employees.csv, train/test.csv, model.pkl
    B->>B: dvc repro (nothing to rerun)
```

## 9. End-to-end MLOps workflow

```mermaid
flowchart TD
    s1["1. Change data, code or params"] --> s2["2. dvc repro<br/>(only changed stages run)"]
    s2 --> s3["3. dvc metrics diff / dvc params diff"]
    s3 --> s4{"Better under the<br/>agreed criteria?"}
    s4 -- "no" --> s1
    s4 -- "yes" --> s5["4. git commit dvc.lock params.yaml metrics"]
    s5 --> s6["5. git tag model-vN"]
    s6 --> s7["6. dvc push + git push --tags"]
    s7 --> s8["7. Teammate: git pull + dvc pull"]
    s8 --> s9["8. Rollback any time:<br/>git switch --detach TAG + dvc checkout"]
```
