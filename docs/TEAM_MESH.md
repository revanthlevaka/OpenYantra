# 🌐 OpenYantra Git-Native Team Memory Mesh & Swarm Soul Matrix (Mandala)

**Target Audience:** Distributed engineering teams, multi-agent swarms, tech leads, and autonomous AI agents.  
**Version:** v7.0.0 ("Mandala" / मण्डल)  
**CLI Subcommands:** `yantra mesh [push|pull|sync|soul]`, `yantra push`, `yantra pull`, `yantra soul`  

---

## 1. Overview & Architecture

When multiple developers or specialized AI agents (e.g. architects, coders, testers, security auditors) collaborate on a repository, individual memory silos quickly diverge. Traditional approaches either force shared state through expensive centralized cloud vector DBs (violating privacy and offline-first principles) or leave developers pasting Markdown notes in PR comments.

**Mandala (मण्डल / "Sacred Circle")** transforms OpenYantra into a **decentralized, peer-to-peer team memory mesh**:
1. **Git-Native Memory Synchronization:** Stores portable, line-delimited cryptographic records in `.openyantra/mesh/mesh.jsonl` committed directly to the git repository.
2. **Deterministic Cryptographic Reconciliation:** Monotonically merges new non-conflicting team beliefs, tasks, and projects. When positions diverge, conflicting entries are quarantined and routed to `SHEET_CORRECTIONS` for human review rather than silently overwriting local state.
3. **Subagent Soul Matrix (Namespace Partitioning):** Partitions agent memory into specialized operational personas (`@architect`, `@coder`, `@tester`, `@security`, `@devops`), isolating task queues and open loops while allowing global architectural beliefs to be shared.

```mermaid
flowchart TD
    subgraph LocalMachineA ["Developer / Agent A"]
        OdsA["Chitrapat (.ods/.db)\nGround Truth"]
        EngineA["GitMeshEngine"]
        SoulA["Soul Matrix\n(@architect)"]
    end

    subgraph GitRepo ["Git Repository Mesh"]
        MeshFile[".openyantra/mesh/mesh.jsonl\n(Deterministic mudra:hash signatures)"]
    end

    subgraph LocalMachineB ["Developer / Agent B (or Swarm Worker)"]
        MeshFile --> EngineB["GitMeshEngine"]
        EngineB --> Recon["Reconciliation Engine"]
        Recon -->|"New Items"| OdsB["Chitrapat (.ods/.db)\nMonotonic Append"]
        Recon -->|"Conflict"| CorrB["🧠 Corrections Sheet\nStatus=Pending"]
        SoulB["Soul Matrix\n(@coder, @tester)"]
    end

    OdsA --> EngineA
    EngineA -->|"yantra mesh push"| MeshFile
```

---

## 2. Core Concepts

### 2.1 The Portable Mesh Record

Team memories are serialized into canonical, machine-readable `MeshRecord` objects:

```json
{
  "id": "a1f9e83b4c1029de",
  "sheet": "Beliefs",
  "topic": "Offline-First Invariant",
  "content": "Never depend on remote cloud APIs for core memory durability",
  "author": "Architect",
  "signature": "mudra:a1f9e83b4c1029de",
  "timestamp": "2026-11-23",
  "status": "Active",
  "metadata": {
    "Domain": "Architecture",
    "Importance": 9
  }
}
```

- **`id` / `signature` (`mudra:<hash>`):** Deterministic SHA-256 digest calculated over `topic|content|author`.
- **`sheet`:** Source domain (`Beliefs`, `Projects`, `Tasks`, `Decisions`).
- **`status`:** Canonical lifecycle state (`Active`, `Pending`, `Committed`).

### 2.2 Deterministic Cryptographic Reconciliation

When running `yantra mesh pull` or `yantra mesh sync`:
- **Identical Records:** Skipped idempotently if local signature and content match.
- **New Records:** Added monotonically to the local Chitrapat (`SHEET_BELIEFS`, `SHEET_TASKS`, or `SHEET_PROJECTS`).
- **Conflicting Records:** If an incoming record targets an existing topic with differing content (e.g. Developer A says "Database: SQLite", Developer B says "Database: PostgreSQL"), the incoming change is **never** applied blindly. Instead, it is routed to `SHEET_CORRECTIONS` with:
  - `Status`: `Pending`
  - `Field`: `Position`
  - `Reason`: `Team Mesh conflict: Incoming belief from <author> differs from local position`
  - `Notes`: Cryptographic signature verification audit trail.

Run `yantra corrections` to inspect and approve incoming changes.

---

## 3. Subagent Soul Matrix (Swarm Partitioning)

In multi-agent architectures, injecting a full monolithic prompt or mixing tasks across roles leads to attention distraction, hallucinations, and context poisoning. The **Soul Matrix** provides role-partitioned working contexts.

### Registered Soul Personas

| Soul Persona | Handle | Role Scope | Focus & Invariants |
| :--- | :--- | :--- | :--- |
| **System Architect** | `@architect` | System boundaries & domain models | High-level invariants, data models, schema decisions. |
| **Core Engineer** | `@coder` | Feature implementation & refactoring | Implementation, algorithms, AST code anchors. |
| **QA Automator** | `@tester` | Test suites & quality gates | Unit, property, integration tests, regression loops. |
| **Security Auditor** | `@security` | Threat modeling & Raksha audits | OWASP hygiene, token masking, secret isolation. |
| **DevOps Engineer** | `@devops` | Pipelines & releases | CI/CD, packaging, latency budgets, deployment. |

### Persona Switching & Working Context

```bash
# List all registered personas, active persona, and role-tagged loops/tasks
yantra mesh soul --list

# Switch active persona to @coder
yantra mesh soul --switch coder

# Output currently active persona
yantra mesh soul --current
# Output: @coder

# Inspect role-scoped working context (active tasks and open loops tagged for this persona)
yantra mesh soul --context
```

When an agent is initialized in a specific subagent role, calling `matrix.get_role_context(oy, role_name)` extracts only the tasks, open loops, and constraints designated for that subagent, maintaining isolation while preserving access to global repository beliefs.

---

## 4. CLI Cheatsheet

OpenYantra provides both namespaced commands under `yantra mesh` and top-level shortcuts for daily developer speed:

```bash
# Push local memories to .openyantra/mesh/mesh.jsonl and auto-commit to Git
yantra mesh push
yantra push -m "chore(mesh): sync architectural decisions"

# Pull remote mesh records and deterministically reconcile into local Chitrapat
yantra mesh pull
yantra pull

# Bi-directional sync (pull remote changes, merge, then export local state)
yantra mesh sync
yantra mesh sync --json

# Soul Matrix Persona Operations
yantra mesh soul --list
yantra mesh soul --switch tester
yantra soul --context
```

---

## 5. Multi-Agent Swarm Integration Example

Here is how an orchestrator or CI worker partitions subagents using the Soul Matrix:

```python
from openyantra.core import OpenYantra
from openyantra.yantra_mesh import SoulMatrix, GitMeshEngine

oy = OpenYantra("chitrapat.ods")
matrix = SoulMatrix()

# 1. Activate Tester Persona
matrix.set_active_role("tester")
ctx = matrix.get_role_context(oy)

print(f"Subagent Tag: {ctx['tag']}")
print(f"Assigned Tasks: {len(ctx['active_tasks'])}")
for t in ctx['active_tasks']:
    print(f" - [{t['Priority']}] {t['Task']}")

# 2. Worker completes tasks and commits team memory
engine = GitMeshEngine(oy)
report = engine.sync(commit_message="feat(qa): record regression test run")
print(f"Mesh sync complete: {report.exported_records} records exported.")
```

---

## 6. Security & Privacy Guarantees

- **Zero Cloud Dependence:** All mesh data lives inside your repository via Git. No external server, account, or API key is required.
- **Cryptographic Audit Trail:** Every record carries an immutable content hash signature (`mudra:<hash>`) linking back to its author and timestamp.
- **Air-Gapped Operation:** Pushing and pulling works fully offline with local git worktrees and bare remotes.
