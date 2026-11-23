# 💭 OpenYantra Counterfactual Dreaming & Cognitive Drift Engine (Nidra-Vichara)

**Target Audience:** Autonomous AI agents, engineering leads, and developers managing evolving long-lived software systems.  
**Version:** v6.6.0 ("Nidra-Vichara" / निद्रा-विचार)  
**CLI Subcommands:** `yantra drift [scan]`, `yantra dream`, `yantra resolve`  

---

## 1. Overview & Architecture

As AI coding agents and development teams work over weeks or months, new session decisions and active tasks inevitably diverge from foundational architectural beliefs. For example:
- A session refactoring the database decides: *"Never use SQLite WAL mode due to file descriptor limits"*, while an established belief mandates: *"Always use SQLite WAL mode for sub-millisecond local concurrency"*.
- An optimization task introduces full table scans, breaching a `<5ms` latency budget SLA.
- A quick PR enables cloud telemetry in a system founded on strict *local-first zero-retention* privacy invariants.

In human cognitive psychology, **slow-wave and REM sleep dreaming** allows the brain to replay episodic memories, test counterfactual scenarios, and prune contradictory pathways. **Nidra-Vichara ("Dream Deliberation")** brings this cognitive safeguard to OpenYantra.

```mermaid
flowchart TD
    subgraph Inputs ["Memory Inputs"]
        Decisions["Recent Session Decisions\n(📅 Session Log)"]
        Tasks["Active In-Progress Tasks\n(✅ Tasks)"]
        Anchors["Code Anchors\n(@yantra AST Directives)"]
    end

    subgraph GroundTruth ["Ground Truth Invariants"]
        Beliefs["Active Foundational Beliefs\n(🧠 Beliefs)"]
        Invariants["Architectural Invariants\n(Local-First, SLA Budgets)"]
    end

    subgraph Engine ["Nidra-Vichara Drift Engine"]
        Matrix["ContradictionMatrix\n- Polarity Negation (Always vs Never)\n- Budget Violations (15ms vs <5ms)\n- Architectural Invariant Checks"]
        Sim["Counterfactual Simulation\n(Local LLM AFM/Ollama or Heuristic)"]
        Score["Drift Score Computation\n(0.0 = Aligned, 1.0 = Critical Clash)"]
    end

    Inputs --> Matrix
    GroundTruth --> Matrix
    Matrix --> Sim
    Sim --> Score

    subgraph Delivery ["Surfacing & Resolution"]
        Brief["Morning Briefing\n(yantra morning)"]
        Dream["Sleep Consolidation\n(yantra dream)"]
        Resolver["Interactive Resolver\n(yantra resolve)"]
    end

    Score --> Brief
    Score --> Dream
    Score --> Resolver
```

### Core Capabilities:
1. **Contradiction Matrix (`openyantra/yantra_drift.py`)**:
   - **Direct Polarity Negation:** Evaluates opposing linguistic keywords (`always` vs `never`, `enable` vs `disable`, `local` vs `cloud`, `sync` vs `async`) sharing common technical topics.
   - **Numerical & Latency Budget Violations:** Parses concrete metric constraints (e.g. `sub-5ms`, `<100ms`, `10000 rows`) and flags recent decisions reporting higher latency or unbounded scans.
   - **Architectural Invariant Enforcement:** Defends core OpenYantra principles (local-first storage, Chitrapat `.ods` ground truth primacy, zero unauthorized cloud retention).
2. **Counterfactual Dreaming (Simulation)**:
   - Evaluates *what breaks at runtime* if both the established belief and the new decision are enforced simultaneously.
   - Executes via local Apple Foundation Model (`/usr/bin/fm respond`), Ollama (`llama3.2`), or deterministic heuristic fallbacks.
3. **Morning Briefing Alerts (`yantra morning`)**:
   - Surfaces high-severity drift warnings in the terminal morning briefing before the engineer starts their workday.
4. **Interactive CLI Resolver (`yantra resolve`)**:
   - Provides four deterministic resolution pathways:
     - `[1] Supersede Belief`: Accept the newer decision and mark the old belief as superseded in `.chitrapat.ods`.
     - `[2] Revert Decision`: Record an explicit revert entry in the Session Log.
     - `[3] Quarantine Decision`: Move the conflicting decision to `✏️ Corrections` for review.
     - `[4] Dismiss`: Acknowledge and accept coexistence as an intentional exception.

---

## 2. CLI Tooling & Workflows

### 1. `yantra drift scan`
Inspects recent session decisions, active tasks, and code anchors against living beliefs and architectural invariants.

```bash
# Standard scan of current repository and active Chitrapat ground truth
yantra drift scan

# Scan with custom session lookback window
yantra drift scan --sessions 50

# Output structured JSON for CI/CD or agent ingestion
yantra drift scan --json

# CI Gate: Exit with non-zero status code if any contradiction is detected
yantra drift scan --strict
```

#### Example Output:
```text
===========================================================================
  ☸ OpenYantra Cognitive Drift & Contradiction Matrix (Nidra-Vichara)
===========================================================================
  Scanned: 14 Beliefs | 28 Decisions | 6 Tasks | 18 Anchors
  Drift Score: 0.65 (Critical Contradiction)

  Found 2 Contradiction(s):

  1. [HIGH] DIRECT_NEGATION: Decision 'Session-#52' vs Belief 'SQLite Concurrency'
     Explanation:    Direct polarity opposition detected regarding 'sqlite, wal': One statement mandates/prefers what the other forbids/avoids.
     Counterfactual: Counterfactual simulation: Maintaining simultaneous adherence to 'Never use SQLite WAL mode' and 'Always use SQLite WAL mode for local concurrency' creates an unresolved cognitive split. Autonomous agents will produce non-deterministic or vacillating behaviors depending on prompt context routing.
     Resolutions:    Supersede belief 'SQLite Concurrency' with new decision | Revert decision in session log | Quarantine decision pending review | Dismiss

  2. [MEDIUM] BUDGET_VIOLATION: Decision 'Session-#52' vs Belief 'Write Latency SLA'
     Explanation:    Numerical budget violation: Statement reports 25.0ms, which exceeds established constraint of 5.0ms.
     Counterfactual: Counterfactual simulation: If changes are deployed alongside the established requirement, cumulative latency will degrade under production loads.
     Resolutions:    Revert or adjust decision parameters to fit budget | Increase budget in belief 'Write Latency SLA' | Dismiss warning

  Recommendations:
    • Resolve 1 high-severity architectural contradiction(s) immediately using `yantra resolve`.
    • Audit 1 budget or task misalignment(s) before closing open loops.

  💡 Run `yantra resolve` to reconcile contradictions interactively.
```

---

### 2. `yantra dream`
Executes autonomous sleep consolidation with cognitive drift analysis:

```bash
# Run one-shot memory consolidation and counterfactual dreaming
yantra dream

# Simulate without writing changes to Chitrapat
yantra dream --dry-run

# Run as background daemon watcher during idle periods
yantra dream --daemon --idle-mins 15
```

---

### 3. `yantra resolve`
Interactive reconciliation wizard to eliminate cognitive dissonance:

```bash
# Launch interactive step-by-step resolution wizard
yantra resolve

# Automatically reconcile using default heuristics (quarantine high severity, supersede direct negations)
yantra resolve --auto

# Batch apply an action across all detected contradictions
yantra resolve --action supersede
yantra resolve --action revert
yantra resolve --action quarantine
yantra resolve --action dismiss
```

#### Interactive Terminal Session:
```text
===========================================================================
  ☸ OpenYantra Cognitive Drift Resolver (Nidra-Vichara)
===========================================================================
  Found 1 contradiction(s) requiring resolution:

  [1/1] [HIGH] Decision 'Session-#52' vs Belief 'SQLite Concurrency'
      Conflict:       Direct polarity opposition detected regarding 'sqlite, wal'
      Source Text:    "Never use SQLite WAL mode; switched to synchronous rollback journal"
      Target Text:    "Always use SQLite WAL mode for local concurrency"

      Choose resolution action:
        [1] Supersede Belief (accept new decision, supersede previous belief)
        [2] Revert Decision (record revert in session log)
        [3] Quarantine Decision (quarantine for manual review)
        [4] Dismiss (acknowledge and ignore warning)
        [q] Quit resolver
      Select option [1-4/q]: 1
      -> Action executed: supersede_belief (success)

  ✨ All selected resolutions applied. Run `yantra drift scan` to verify.
```

---

## 3. Morning Briefing Integration (`yantra morning`)

Every morning or on your first terminal interaction, OpenYantra checks for cognitive drift and displays clear alerts if recent work diverged from foundational principles:

```text
========================================================
  Good morning, Alice. OpenYantra v7.0.0
  2026-11-23
========================================================

  ⚠️   Cognitive Drift Alerts (Score: 0.65, 2 items):
     [HIGH] Decision 'Session-#52' vs Belief 'SQLite Concurrency'
       -> Direct polarity opposition detected regarding 'sqlite, wal'
     [MEDIUM] Decision 'Session-#52' vs Belief 'Write Latency SLA'
       -> Numerical budget violation: Statement reports 25.0ms, exceeds 5.0ms
     Action: Run `yantra resolve` to reconcile contradictions.

  🔓  Open Loops (3 total):
     [Critical] Optimize database cache write path
...
```

---

## 4. Python API Reference

```python
from openyantra import OpenYantra
from openyantra.yantra_drift import DriftEngine, ContradictionMatrix

oy = OpenYantra("~/openyantra/chitrapat.ods")

# 1. Initialize Drift Engine
engine = DriftEngine(oy, provider="auto")

# 2. Run Drift Analysis
report = engine.analyze(recent_sessions_count=30, include_tasks=True, include_anchors=True)

print(f"Drift Score: {report.drift_score:.2f}")
for c in report.contradictions:
    print(f"Conflict: {c.source_identifier} clashes with {c.target_identifier}")
    print(f"Counterfactual: {c.counterfactual_simulation}")

# 3. Resolve programmatically
if report.contradictions:
    result = engine.resolve_contradiction(
        report.contradictions[0],
        chosen_action="supersede_belief",
        resolution_notes="Adopted new architectural consensus"
    )
    print(f"Resolved: {result['status']}")
```
