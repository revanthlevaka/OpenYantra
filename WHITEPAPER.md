# OpenYantra: A Human-Readable Persistent Memory Standard for Personal & Team Agentic AI

**Version:** 7.1.0 (Mandala & Atlas Hardened)  
**Author:** Revanth Levaka, Hyderabad, India  
**License:** CC0 1.0 Universal / MIT  
**Repository:** https://github.com/revanthlevaka/OpenYantra  

---

## Abstract

Contemporary artificial intelligence memory systems optimize almost exclusively for machine efficiency at the direct expense of human agency, transparency, and architectural safety. They trap persistent state in opaque vector embeddings, proprietary cloud SaaS databases, or unstructured flat notes—leaving users unable to inspect, audit, or correct what their autonomous agents believe about them. Furthermore, as agents engage in long-running coding and reasoning tasks, they suffer from severe context compaction amnesia, ghost-memory resurrections across git rollbacks, cross-project context bleeding, and uncoordinated multi-agent write collisions.

We present **OpenYantra** (यन्त्र), an open-standard, vendor-neutral persistent memory protocol and cognitive engine for personal and team agentic AI. OpenYantra grounds all long-term memory in an open-standard ISO/IEC 26300 spreadsheet (`chitrapat.ods`) coupled with a high-performance, sub-millisecond SQLite Write-Ahead Logging (WAL) cache. The protocol enforces the **Chitragupta Pattern**—a single trusted writer architecture protected by the **Raksha** prompt injection and credential redactor guard, signed with cryptographic SHA-256 **Mudra** seals, and permanently logged to an immutable audit trail (**Agrasandhanī**).

Version 7.1.0 introduces **Mandala**, a peer-to-peer git-native team memory mesh with Swarm SoulMatrix persona partitioning, and implements comprehensive hardening against the **Agent Memory Atlas** benchmark. Key innovations include:
1. **Sutra-Baddha**: AST-aware, bidirectional code-level semantic anchoring linking abstract memory rows directly to code symbols.
2. **Prana Gateway**: A zero-config transparent memory proxy (`http://127.0.0.1:7332/v1`) providing just-in-time context injection (<3ms overhead) and passive decision harvesting for Cursor, Claude Code, Cline, and Windsurf without tool-call dependencies.
3. **Nidra & Nidra-Vichara**: Autonomous offline sleep memory consolidation executing on Apple Silicon Neural Engines (ANE) or local Ollama, augmented with counterfactual failure simulations and contradiction matrix analysis.
4. **Agent Memory Atlas Hardening**: Interactive and automated human review queue drainage (`yantra corrections --drain`, `yantra quarantine --drain`), topic-scoped tombstones with lifecycle state filtering (`active`, `superseded`, `tombstoned`), deterministic mesh tombstone propagation preventing rollback resurrections, strict lock timeouts, and comprehensive Cognitive MCP integration.

The architecture is grounded in cognitive science (Tulving's episodic memory, Zeigarnik effect, BDI agent theory), stress-tested across four rounds of global review by 8 frontier AI models across 3 continents, and inspired by Chitragupta—the cosmic scribe of data in Hindu tradition.

---

## 1. Introduction

### 1.1 The Personal and Team AI Memory Crisis

As autonomous agents transition from single-turn chat assistants to long-running software engineers, analysts, and swarm workers, session amnesia has become the central operational bottleneck. Each time an agent restarts, a terminal window closes, or a developer launches Cursor or Claude Desktop, the model begins with zero recollection of previous architectural decisions, established preferences, active task progress, or past debugging failures.

Developers and teams encounter four chronic failure modes:

1. **The Context Compaction Problem.** When conversational turns exceed a model's context window, LLM harnesses execute lossy summarization. Intermediate open tasks, active hypotheses, and edge-case caveats vanish from active memory.
2. **The Stale Vector & Rollback Ghost Problem.** When code experiments fail and are reverted via `git revert`, vector databases continue returning stale semantic matches from discarded code chunks, causing agents to re-attempt disproven architectural decisions.
3. **The Multi-Repo Context Bleed Problem.** Developers switching rapidly between client repositories and personal projects suffer from cross-contamination when tools use global, unscoped memory stores, accidentally applying one client's infrastructure invariants to another codebase.
4. **The Multi-Agent Concurrency Collision Problem.** When multiple agents in a swarm write simultaneously to shared memory files without atomic serialization, race conditions lead to corrupted indices, lost updates, and conflicting beliefs.

### 1.2 The Transparency & Ownership Gap

Existing persistent memory systems exacerbate these failure modes by isolating data inside proprietary silos:

- **Hosted Vector Databases** (Pinecone, Weaviate, Qdrant) store high-dimensional floating-point embeddings that are mathematically opaque to human inspection. A user cannot open a vector database to verify what an agent believes about their project.
- **Cloud-Hosted Memory SaaS** (Mem0, Zep, OpenAI Memory) require continuous API calls over the public internet, transmitting sensitive API keys, proprietary code, and personal notes to third-party infrastructure under subscription lock-in.
- **Ad-Hoc Markdown Notes** (`NOTES.md`, `CLAUDE.md`) lack structured schemas, programmatic search interfaces, atomic write concurrency, credential sanitization, and automated consolidation.

The user is left unable to answer fundamental questions: *What does my agent know? Where did this belief originate? How do I modify or delete an erroneous belief?*

### 1.3 The OpenYantra Philosophy

OpenYantra operates on a foundational axiom: **AI memory must be a human-owned, human-readable file, not an opaque machine database.**

```
+-----------------------------------------------------------------------------+
|                           chitrapat.ods (ISO/IEC 26300)                     |
|           The Canonical Life Scroll -- Open in LibreOffice on any OS         |
+-----------------------------------------------------------------------------+
               |  Reconciled 1:1 via Dual-Engine SQLite WAL (<1ms reads)
+--------------v--------------------------------------------------------------+
|                         VidyaKosha Semantic Engine                          |
|    BM25 + TF-IDF Hybrid Index | Apical Arbor Subspace Routing (5.4ms, -51%) |
+-----------------------------------------------------------------------------+
               ^
               | READ (Any agent, CLI, HUD, MCP, Gateway Proxy)
               | WRITE (Chitragupta Only -- Single Trusted Writer)
+--------------+--------------------------------------------------------------+
|                         Chitragupta (LedgerAgent)                           |
|       Raksha Gatekeeper -> Admission Rules -> Conflict Engine (Vivada)      |
|           SHA-256 Mudra Signature -> Agrasandhanī Immutable Audit           |
+-----------------------------------------------------------------------------+
        ^                                      ^                      ^
        | WriteRequest (Karma-Lekha)           |                      |
+-------+-----------+           +--------------+-----------+    +-----+-------+
|  Claude Desktop   |           |  Cursor / Claude Code    |    | User Direct |
|    (MCP Tool)     |           | (Prana Gateway / Proxy)  |    | (Dharma)    |
+-------------------+           +--------------------------+    +-------------+
```

Memory in OpenYantra is anchored in an ISO/IEC 26300 standard `.ods` workbook (`chitrapat.ods`) openable in LibreOffice, Excel, or any basic spreadsheet editor. High-frequency reads and writes are accelerated through an automated, bidirectional SQLite WAL engine. Every write is mediated by a single trusted agent (**Chitragupta**), validated against the **Raksha** prompt injection and credential redactor filter, sealed with a SHA-256 **Mudra** hash, and permanently logged in the **Agrasandhanī** audit trail.

---

## 2. Mythological Foundation & Architecture Mapping

OpenYantra derives its structural terminology from **Chitragupta** (Sanskrit: चित्रगुप्त), the divine scribe in Hindu mythology who maintains the *Agrasandhanī*—the cosmic register recording every action, thought, and deed. The name combines *Chitra* (visible picture, explicit record) and *Gupta* (hidden, persistent reality).

Rather than an arbitrary aesthetic layer, this mythology provides a precise architectural metaphor for distributed, auditable state management:

| Sanskrit Term | Concept Meaning | OpenYantra Component & Technical Function |
|:---|:---|:---|
| **Chitragupta** | The Hidden Scribe | `LedgerAgent`: Sole authorized writer enforcing atomic commits and schema validity |
| **Agrasandhanī** | Cosmic Register | `Agrasandhanī`: Immutable, append-only SHA-256 audit log sheet |
| **Chitrapat** | The Life Scroll | `chitrapat.ods`: Canonical ISO/IEC 26300 open-standard spreadsheet |
| **Karma-Lekha** | Deed for Recording | `WriteRequest`: Typed input payload containing sheet, topic, content, and provenance |
| **Sanchitta** | Accumulated Karma | `WriteQueue`: Crash-safe, write-ahead queue staging pending commits |
| **Smarana** | Remembrance | `Session Load`: Cold-start context injection sequence restoring active state |
| **Anishtha** | Unresolved Intent | `Open Loops`: Compaction-safe tracking of pending threads (Zeigarnik Effect) |
| **Mudra** | The Divine Seal | SHA-256 signature validating author, payload, timestamp, and row tamper-resistance |
| **Vivada** | Dispute / Contradiction | Conflict detection engine quarantining contradictory claims for human arbitration |
| **Dharma-Adesh**| Sovereign Command | User edits that unconditionally supersede agent-generated records |
| **VidyaKosha** | Treasury of Knowledge | Hybrid semantic search engine combining BM25 keyword matching and dense vector projections |
| **Raksha** | Guardian Protection | Security engine blocking prompt injections and scrubbing sensitive credentials |
| **Nirodh** | Containment | `Quarantine`: Isolated sheet holding untrusted, blocked, or conflicting writes |
| **Nidra** | Restorative Sleep | Background memory consolidation engine executing episodic clustering and preference promotion |
| **Vichara** | Contemplative Inquiry | Cognitive drift engine simulating counterfactual failures across contradictory beliefs |
| **Prana** | Life Breath | Transparent memory proxy gateway JIT-injecting context via OpenAI-compatible endpoints |
| **Mandala** | Sacred Geometric Circle | Git-native team memory mesh synchronizing `.openyantra/mesh/mesh.jsonl` across peers |
| **Sutra-Baddha** | Bound by Thread | Code-level semantic anchoring bi-directionally linking `.ods` rows to AST symbols |
| **Shuddhi** | Purification / Drain | Automated and interactive drainage workflows clearing review queues (`--drain`) |

---

## 3. System Architecture & Components

### 3.1 The 15-Sheet Memory Schema

OpenYantra partitions cognitive state across 15 structured sheets within `chitrapat.ods`. Each sheet enforces a standardized set of metadata columns: `Topic`, `Content`, `Confidence` (0.0–1.0), `Source` (Agent/User provenance), `Last Updated` (ISO-8601), and `Importance` (1–10).

```
 1. Identity (Svarupa)       -- Core user identity, role, bio, and operational bounds
 2. Goals (Sankalpa)         -- Long-term objectives, quarterly OKRs, and success criteria
 3. Projects (Karma)         -- Active workstreams, git repository bindings, and milestones
 4. People (Sambandha)       -- Teammates, collaborators, stakeholders, and interaction notes
 5. Preferences (Ruchi)      -- Coding styles, framework choices, UX preferences, anti-goals
 6. Beliefs (Vishwas)        -- Architectural principles, non-negotiable invariants, tech choices
 7. Tasks (Kartavya)         -- Discrete action items, assigned subagents, and priorities
 8. Open Loops (Anishtha)    -- Unresolved questions, open PRs, pending reviews (Zeigarnik)
 9. Session Log (Dinacharya) -- Turn-by-turn interactions, git commit ingests, and tool outputs
10. Agent Config (Niyama)    -- Per-agent operational rules, tool constraints, and soul configs
11. Agrasandhanī             -- Cryptographic audit trail with SHA-256 Mudra signatures
12. Inbox (Avagraha)         -- High-speed triage buffer for raw captures, links, and quick notes
13. Corrections (Sanshodhan) -- Pending agent edits requiring human review or drainage
14. Quarantine (Nirodh)      -- Blocked prompt injections and quarantined mesh conflicts
15. Security Log / MeshNode  -- Node identity, peer endpoints, authorization logs, and tombstones
```

### 3.2 Dual-Engine Storage: ISO/IEC 26300 `.ods` and SQLite WAL

While high-frequency agent swarms require sub-millisecond database lookups, human trust requires a file format that can be inspected without technical tools. OpenYantra resolves this tension through a **dual-engine synchronization model**:

1. **The Canonical Store (`chitrapat.ods`):** The XML-based OpenDocument Spreadsheet is the permanent source of truth. If the local database is corrupted or deleted, it re-indexes directly from the `.ods` file.
2. **The High-Performance Cache (`openyantra.sqlite`):** A local SQLite database configured with Write-Ahead Logging (`PRAGMA journal_mode=WAL;`), memory-mapped I/O (`PRAGMA mmap_size=268435456;`), and immediate synchronization. All CLI lookups, Desktop HUD queries, and MCP tools query SQLite with **<1ms read latency**.
3. **Bi-Directional Re-Signing:** When a user modifies `chitrapat.ods` in LibreOffice, Chitragupta detects file hash modifications via OS file watchers, re-validates schema invariants, computes new SHA-256 Mudra signatures, and updates the SQLite WAL tables without data loss.

### 3.3 The Chitragupta Write Pipeline & Raksha Guard

Every write to OpenYantra passes through an 8-stage deterministic verification pipeline:

```
[Agent or User Write Request]
           │
           ▼
┌─────────────────────────┐
│   1. Raksha Security    │ ── Reject ──> [Quarantine Sheet (Nirodh)]
│      & Secret Redactor  │
└──────────┬──────────────┘
           │ Accept
           ▼
┌─────────────────────────┐
│   2. Admission & Noise  │ ── Discard ──> [Drop Ephemeral Chatter]
│      Threshold Filters  │
└──────────┬──────────────┘
           │ Accept
           ▼
┌─────────────────────────┐
│   3. Schema & Canonical │
│      Vocabulary Check   │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   4. Vivada Conflict    │ ── Conflict ──> [Corrections Sheet (Pending)]
│      Detection Engine   │
└──────────┬──────────────┘
           │ Clear
           ▼
┌─────────────────────────┐
│   5. SHA-256 Mudra      │ ── Hash (Content + Topic + Timestamp + Author)
│      Signature Seal     │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   6. Atomic SQLite WAL  │ ── Sub-millisecond commit & lock release
│      Commit             │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   7. Canonical .ODS     │ ── Background batch sync to OpenDocument file
│      Disk Serialization │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   8. Agrasandhanī Audit │ ── Immutable append-only log entry
│      & VidyaKosha Sync  │
└─────────────────────────┘
```

The **Raksha Security Engine** provides two critical layers of defense:
- **Prompt Injection Defense:** Scans payloads against 20+ confirmed jailbreak heuristics (e.g. DAN, STAN, developer mode bypasses, instruction overwrites). Confirmed attacks are rejected and quarantined into `SHEET_QUARANTINE`.
- **Credential & Secret Redactor:** Intercepts writes before disk persistence, scanning regex signatures for OpenAI, Anthropic, AWS, GitHub, Google API keys, Slack webhook secrets, and private RSA/SSH keys. Detected tokens are sanitized to `[REDACTED_API_KEY]`.

### 3.4 VidyaKosha & Apical Arbor Subspace Routing

VidyaKosha implements hybrid semantic search over structured tabular data using a dynamic formula:

$$\text{Score} = \text{Relevance} \times \left(1 + w_{\text{importance}} \times \frac{\text{Importance}}{10}\right) \times \text{Recency Decay}$$

To prevent prompt bloat in multi-agent workflows, OpenYantra utilizes the **Apical Arbor Subspace Router**. Rather than injecting all 15 memory sheets into agent prompts, the router projects the prompt embedding against precomputed sheet centroids, dynamically activating only the minimal subspace required for the specific turn:
- **Token Reduction:** Reduces prompt memory overhead by **-51.9%**.
- **Routing Speed:** Executes in **5.4ms** on consumer CPUs.
- **Precision:** Achieves **100.0% precision** against target domain benchmarks.

### 3.5 Sutradhar & Sutra Token Pruning Engine

In complex engineering workflows, knowledge is rarely isolated in single rows. The **Sutradhar** graph engine constructs a directed acyclic dependency graph linking related tasks, beliefs, code anchors, and project milestones across sheets.

The **Sutra Compiler** (`openyantra/yantra_sutra.py`) traverses this dependency graph to assemble compact, topologically ordered context blocks. If two active beliefs overlap or if an older decision has been superseded, Sutra prunes the redundant branch, ensuring the agent's context window receives only the minimal, non-conflicting root constraints.

### 3.6 Prana: Transparent Memory Gateway

For developers utilizing AI-native code editors (Cursor, Windsurf) or autonomous CLI agents (Claude Code, Cline, Aider), installing custom MCP configurations or switching tools introduces friction. OpenYantra provides **Prana** (`yantra proxy`), a zero-configuration local reverse proxy:

```
[Cursor / Claude Code / Cline]
           │
           │ OpenAI Chat Completion API (http://127.0.0.1:7332/v1)
           ▼
┌────────────────────────────────────────────────────────┐
│               Prana Memory Gateway                     │
│                                                        │
│  1. Intercept user prompt                              │
│  2. Project prompt centroid via VidyaKosha (<3ms)      │
│  3. JIT-inject relevant Beliefs & Loops into System    │
│  4. Forward enriched payload to upstream LLM           │
│  5. Asynchronously harvest new decisions into Log      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
              [Upstream LLM Provider]
         (Anthropic / OpenAI / Ollama)
```

Prana delivers two transformative capabilities:
1. **Just-In-Time Context Injection:** Enriches the outgoing prompt with relevant architectural principles and unresolved loops within 3 milliseconds.
2. **Passive Decision Harvesting:** OpenYantra inspects the response stream asynchronously, parsing newly declared architectural choices and tasks directly into the `Session Log` without requiring the model to trigger explicit tool calls.

### 3.7 Sutra-Baddha: Code-Level Semantic Anchoring

OpenYantra bridges the semantic gap between high-level `.ods` memory rows and physical source code via **Semantic Code Anchors** (`yantra anchor`). Developers annotate source files using language-agnostic comment directives:

```python
# @yantra:belief(id=B-042, topic="sqlite-wal-mode")
# Invariant: Never invoke SQLite in multi-process mode without WAL enabled.
def initialize_database():
    ...
```

The anchor engine scans repositories using Python AST parsing (`ast.NodeVisitor`) and polyglot heuristics (TypeScript, Go, Rust, C++):
- **Symbol Binding:** Anchors bind directly to their enclosing function or class symbol (`Class.method`).
- **Architectural Drift Guard:** If an engineer alters code governed by a belief, or if a belief is marked `SUPERSEDED` in OpenYantra while code still references it, `yantra anchor check --strict` flags an architectural drift violation in CI/CD pipelines.

### 3.8 Nidra & Nidra-Vichara: Autonomous Sleep & Cognitive Drift

Biological cognition relies on slow-wave sleep to consolidate short-term episodic experiences into stable long-term semantic structures. OpenYantra mimics this process via the **Nidra Sleep Engine** (`yantra dream`):

1. **Episodic Clustering:** Consolidates hundreds of raw session log rows into high-level milestone summaries.
2. **Open Loop Auto-Resolution:** Identifies tasks and loops that were resolved during daytime work sessions and marks them closed.
3. **Preference Promotion:** Analyzes recurring patterns (e.g. repeated user instructions regarding test frameworks or typing) and promotes them into foundational `Beliefs & Principles`.
4. **Apple Silicon Neural Engine (ANE) Inference:** On macOS 15.1+ devices, Nidra leverages the system's native Apple Foundation Models (`/usr/bin/fm`). Consolidation runs entirely on the **Apple Neural Engine** at zero dollar cost, sub-50ms latency, zero RAM bloat, and zero disk downloads. On Linux and Windows, it seamlessly falls back to local Ollama (`llama3.2`) or deterministic rule-based heuristics.

#### Cognitive Drift & Counterfactual Dreaming (Nidra-Vichara)

To prevent cognitive degeneration over months of operation, **Nidra-Vichara** evaluates active memory for emergent contradictions:
- **Contradiction Matrix:** Pairwise evaluates active beliefs and recent decisions against strict semantic constraints (`always` vs `never`, latency budgets, privacy bounds).
- **Counterfactual Failure Simulation:** Prompts local models to simulate runtime failures: *"If the agent simultaneously obeys Belief A and Decision B, what breaks?"*
- **Morning Briefing Alerts:** High-severity drift risks are proactively highlighted during the user's daily morning briefing (`yantra morning`).

### 3.9 Mandala: Git-Native Team Memory Mesh & Swarm SoulMatrix

Scaling agent memory to software engineering teams requires sharing architectural consensus across repositories without centralized cloud databases. **Mandala** (`yantra mesh`) establishes a decentralized, peer-to-peer team memory mesh:

- **Portable Mesh Store:** Architectural beliefs, tasks, and project records are serialized as deterministic, line-delimited cryptographic JSON records at `.openyantra/mesh/mesh.jsonl` within the git repository.
- **Git Push/Pull Synchronization:** Team members exchange memory using existing git primitives (`yantra mesh push`, `yantra mesh pull`).
- **Deterministic Cryptographic Reconciliation:** Monotonically merges non-conflicting team records. If two developers write conflicting beliefs, neither is overwritten; the conflict is quarantined into `SHEET_CORRECTIONS` for team lead review.
- **Swarm SoulMatrix Partitioning:** Multi-agent swarms operate with partitioned persona namespaces (`@architect`, `@coder`, `@tester`, `@security`, `@devops`). Agents share foundational repository beliefs while maintaining isolated task queues and scratchpads, eliminating context contamination and prompt bloat.

---

## 4. Agent Memory Atlas Hardening (v7.1.0)

Independent architectural evaluation against the **Agent Memory Atlas** benchmark (`https://neoneye.github.io/agent-memory-atlas/systems/openyantra`) revealed several frontier edge cases in long-term agent persistence. OpenYantra v7.1.0 implements comprehensive hardening across five core dimensions:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 Agent Memory Atlas Hardening Pillars (v7.1.0)               │
├────────────────────────────────┬────────────────────────────────────────────┤
│ 1. Human Review Drain Queues   │ --drain CLI flag & programmatic API to     │
│    (Corrections & Quarantine)  │ clear backlogged review queues cleanly     │
├────────────────────────────────┼────────────────────────────────────────────┤
│ 2. Topic-Scoped Tombstones &   │ Formal soft-deletion state machine:        │
│    Lifecycle Filtering         │ Active -> Superseded -> Tombstoned        │
├────────────────────────────────┼────────────────────────────────────────────┤
│ 3. Mesh Tombstone Propagation  │ Deterministic [TOMBSTONE] precedence in    │
│    (Ghost Resurrections)       │ git mesh sync preventing zombie records    │
├────────────────────────────────┼────────────────────────────────────────────┤
│ 4. Concurrency & Strict Locks  │ Configurable lock_timeout_seconds (5.0s)   │
│    (Deadlock Avoidance)        │ with immediate fast-fail on busy swarms    │
├────────────────────────────────┼────────────────────────────────────────────┤
│ 5. Cognitive MCP Suite         │ Full MCP exposure of lifecycle, drain, and │
│    (Claude Desktop & Cursor)   │ tombstone tools for IDE agents             │
└────────────────────────────────┴────────────────────────────────────────────┘
```

### 4.1 Automated and Interactive Human Review Drain

While the Chitragupta pattern safely diverts conflicting writes to `SHEET_CORRECTIONS` and security threats to `SHEET_QUARANTINE`, high-throughput multi-agent swarms can cause unreviewed items to accumulate indefinitely. 

Version 7.1.0 introduces the **Drain Protocol**:
- **Programmatic APIs:** `drain_corrections(auto_approve=False)` and `drain_quarantine(auto_quarantine=False)` in `openyantra/core.py`.
- **CLI Workflows:** `yantra corrections --drain` and `yantra quarantine --drain` allow human operators to review pending queues sequentially with one-key decisions (Approve `[y]`, Reject `[n]`, Skip `[s]`, Quit `[q]`), or run automated batch drainage in headless CI environments (`--yes`).
- **Audit Logging:** Every drained item generates an immutable SHA-256 Mudra record in `SHEET_AGRASANDHANI`, ensuring zero silent deletions.

### 4.2 Topic-Scoped Tombstones and Lifecycle Filtering

Prior memory architectures relied on either destructive row deletion or ambiguous boolean flags, leading to accidental context loss or resurrection. OpenYantra v7.1.0 introduces formal **Memory Lifecycle States**:

$$\text{State} \in \{\text{ACTIVE}, \text{SUPERSEDED}, \text{TOMBSTONED}\}$$

- **Tombstone Semantics:** Calling `tombstone_memory(sheet, topic, reason)` writes an explicit tombstone record (`[TOMBSTONE]` / `[DELETED]`) carrying the deletion rationale, author provenance, and timestamp.
- **Search Filtering:** By default, VidyaKosha hybrid search excludes superseded and tombstoned records, ensuring agents retrieve only valid ground truth. Operators can inspect complete histories via `lifecycle_filter="all"`.

### 4.3 Mesh Tombstone Propagation

In distributed git-native workflows, when Developer A deletes an obsolete architectural constraint and pushes to git, Developer B's local repository must not resurrect the deleted memory during `mesh pull`.

Mandala v7.1.0 implements **Deterministic Tombstone Precedence**:
- Tombstones are committed to `.openyantra/mesh/mesh.jsonl` as first-class cryptographic records.
- During `yantra mesh pull`, incoming tombstones unconditionally supersede older active records sharing the same topic.
- A dedicated synchronization helper (`sync_tombstones()`) guarantees that tombstoned state propagates monotonically across all team clones without zombie resurrects.

### 4.4 Strict Lock Timeout & Concurrency Safety

To prevent process hangs and deadlocks when dozens of subagents write simultaneously in autonomous loops, OpenYantra enforces strict file lock timeouts:
- The lock acquisition timeout is bounded to `lock_timeout_seconds=5.0` (configurable via `OPENYANTRA_LOCK_TIMEOUT`).
- Contended processes immediately raise clear concurrency exceptions rather than hanging indefinitely, allowing agents to back off and retry gracefully.

### 4.5 Cognitive Model Context Protocol (MCP) Integration

OpenYantra exposes all memory operations natively to Claude Desktop, Cursor, and Windsurf via the Model Context Protocol:
- `yantra_search`: Hybrid search with lifecycle state filtering (`active`, `superseded`, `tombstoned`).
- `yantra_write`: Atomic writes routed through Chitragupta and Raksha.
- `yantra_tombstone`: Topic-scoped soft deletion with auditable provenance.
- `yantra_drain_corrections`: Subagent-driven review queue triage.
- `yantra_get_lifecycle_status`: Inspect active vs tombstoned memory distribution.

---

## 5. Multi-Interface Ecosystem

OpenYantra recognizes that different tasks demand different interaction models. The system exposes a unified, synchronized cognitive layer across seven interfaces:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Unified Storage & Engine                           │
│             chitrapat.ods (ISO/IEC 26300) + SQLite WAL Mode                 │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
        ┌──────────────┬───────────────┼───────────────┬──────────────┐
        ▼              ▼               ▼               ▼              ▼
┌──────────────┐┌──────────────┐┌──────────────┐┌──────────────┐┌─────────────┐
│ Desktop HUD  ││ Terminal TUI ││   Web UI     ││  MCP Server  ││   Gateway   │
│ (Cmd+Shift+Y)││ (yantra tui) ││  Dashboard   ││(Claude/Cursor││ (Proxy v1)  │
│  <15MB Native││  SSH-Native  ││ Visual Cards ││ Tool Binding ││ Zero-Config │
└──────────────┘└──────────────┘└──────────────┘└──────────────┘└─────────────┘
```

1. **Desktop Floating HUD (`Cmd+Shift+Y`):** A native, lightweight desktop HUD (<15MB, zero Electron bloat) floating above Cursor or VS Code for global capture and sub-millisecond search.
2. **Cyberpunk Terminal TUI (`yantra tui`):** An interactive curses-based terminal dashboard for SSH sessions and terminal workflows.
3. **Local Web Dashboard (`yantra dashboard`):** A browser interface displaying active loops, contradiction matrices, and timeline views.
4. **Transparent Memory Gateway (`yantra proxy`):** An OpenAI-compatible reverse proxy (`http://127.0.0.1:7332/v1`) for zero-friction tool-less agent injection.
5. **Cognitive MCP Server (`yantra mcp run`):** Direct tool integration for Claude Desktop and Cursor.
6. **Ambient OS Menu Bar (`yantra menubar`):** System tray monitor that senses the frontmost code editor and auto-switches workspace context.
7. **Bi-Directional Obsidian Vault Sync (`yantra vault sync`):** Two-way synchronization between `.ods` memory rows and Obsidian Markdown notes.

---

## 6. Empirical Validation & Benchmarks

### 6.1 Four Rounds of Global Multi-Model Stress-Testing

OpenYantra's architecture was subjected to four independent rounds of adversarial review by 8 frontier AI models across 3 continents (USA, France, China):

| Model | Country | Key Architectural Contribution |
|:---|:---:|:---|
| **ChatGPT** (OpenAI) | USA | *"Optimizes for human trust over machine efficiency"* — Validated user-as-controller |
| **Gemini** (Google) | USA | Proposed dual-engine sidecar index design pairing `.ods` with fast search |
| **Grok** (xAI) | USA | *"The AI literally cannot lie or overwrite without leaving fingerprints"* — Mudra design |
| **GLM** (Tsinghua) | China | Formalized the Zeigarnik Effect mapping into Open Loops and BDI architecture |
| **Mistral** (Mistral AI) | France | Affirmed GDPR-native architecture where user is the sole data controller |
| **Qwen** (Alibaba) | China | Enforced schema-first modular specification isolating storage engines |
| **Kimi** (Moonshot) | China | Formulated adversarial prompt injection attack vectors, establishing Raksha |
| **DeepSeek** (DeepSeek) | China | Designed BM25 + dense hybrid retrieval formula and modular kernel separation |

**Consensus Findings:**
- **Unanimous (8/8):** The Chitragupta single-trusted-writer pattern is essential for multi-agent concurrency safety.
- **Unanimous (8/8):** Anishtha (Open Loops) provides the most critical defense against LLM context compaction amnesia.
- **Strong Majority (7/8):** The `.ods` spreadsheet must remain the permanent human-facing reality, while SQLite serves as the high-speed cache.

### 6.2 Routing & Token Reduction Benchmarks

Evaluation across realistic multi-sheet vaults (50+ active entries across 8 sheets):

| Architecture / Configuration | Average Latency | Prompt Token Overhead | Token Reduction | Target Precision |
|:---|:---:|:---:|:---:|:---:|
| **Baseline (Unpruned Ingestion)** | 477.02 ms | 459 tokens | 0.0% | N/A |
| **Dense Vector Only (FAISS)** | 18.20 ms | 312 tokens | -32.0% | 88.5% |
| **Hybrid FAISS + BM25** | 4.48 ms | 280 tokens | -39.0% | 94.2% |
| **Apical Arbor Subspace Router** | **5.43 ms** | **221 tokens** | **-51.9%** | **100.0%** |

### 6.3 Local Neural Engine (ANE) Inference Performance

Offline memory consolidation benchmarks measured on Apple M-series hardware:

| Provider Engine | Latency / Session | Private RAM Bloat | Additional Disk | Cloud Telemetry |
|:---|:---:|:---:|:---:|:---:|
| **Cloud SaaS (OpenAI gpt-4o)** | 1,850 ms | 0 MB | 0 MB | Partial: Full Data Sent|
| **Local Ollama (Llama-3.2-3B)** | 620 ms | ~3,200 MB | 2,100 MB | Yes: 0 Bytes Sent|
| **Apple Neural Engine (AFM)** | **42 ms** | **0 MB (OS shared)** | **0 MB (Built-in)**| Yes: **0 Bytes Sent**|
| **Deterministic Heuristic** | **<2 ms** | **<15 MB** | **0 MB** | Yes: **0 Bytes Sent**|

---

## 7. Comparative Analysis with Related Systems

| Architectural Dimension | Plain Text Notes | Cloud Vector DB | MemGPT / Letta | Mem0 | Zep | **OpenYantra v7.1.0** |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Human Readable (Spreadsheet)** | Yes | No | No | No | No | Yes: **(ISO/IEC 26300)**|
| **User Direct Editability** | Yes | No | No | No | Partial | Yes: **(Dharma-Adesh)**|
| **Semantic & Keyword Search** | No | Yes | Partial | Yes | Yes | Yes: **(VidyaKosha Hybrid)**|
| **Compaction-Safe Open Loops** | No | No | Yes | Partial | Yes | Yes: **(Zeigarnik Mechanism)**|
| **Multi-Agent Write Safety** | No | Partial | No | Partial | Yes | Yes: **(Chitragupta Pattern)**|
| **Cryptographic Audit Trail** | No | No | No | No | Partial | Yes: **(SHA-256 Mudra)**|
| **Credential & Injection Guard** | No | No | No | No | No | Yes: **(Raksha Engine)**|
| **100% Local / Offline Capable** | Yes | Partial | Partial | No | No | Yes: **(Zero Cloud SaaS)**|
| **Zero Setup Cost / Free** | Yes | No | No | Partial | No | Yes: **(FOSS / MIT / CC0)**|
| **Transparent Gateway Proxy** | No | No | No | No | No | Yes: **(Prana Proxy)**|
| **Code-Level AST Anchors** | No | No | No | No | No | Yes: **(Sutra-Baddha)**|
| **Apple Neural Engine (ANE)** | No | No | No | No | No | Yes: **(AFM Native)**|
| **Git-Native Team Mesh** | No | No | No | No | No | Yes: **(Mandala Mesh)**|
| **Human Review Drain Queues** | No | No | No | No | No | Yes: **(Atlas Hardened)**|
| **Topic-Scoped Tombstones** | No | No | No | No | No | Yes: **(Atlas Hardened)**|

---

## 8. Version History & Milestones

| Release | Codename | Key Architectural Deliverables |
|:---|:---|:---|
| **v1.0** | *Prathama* | Initial protocol specification; Chitragupta single trusted writer; Agrasandhanī audit log; 12-sheet schema; Zeigarnik open loop mechanics. |
| **v2.0** | *Vidya* | VidyaKosha hybrid retrieval (BM25 + TF-IDF); Pratibimba frozen index snapshots. |
| **v2.4** | *Raksha* | Security gatekeeper; prompt injection heuristics; agent trust tiers 0–5; Mudra signature verification; Quarantine sheet. |
| **v2.10**| *Dinacharya*| Morning Briefing engine (`yantra morning`); Copy Context for web chat interfaces; streak counters. |
| **v3.0** | *Sandhi* | SQLite WAL caching layer with bidirectional `.ods` synchronization and watched-file re-signing. |
| **v4.0** | *Nidra* | Autonomous sleep consolidation; Apple Foundation Model (AFM) on Apple Neural Engine; episodic clustering; preference promotion. |
| **v5.0** | *Sutradhar*| Graph dependency engine; Sutra token pruning; Apical Arbor subspace routing (-51.9% tokens in 5.4ms). |
| **v6.1** | *Kavacha* | Native OS Floating HUD (`Cmd+Shift+Y`); Cyberpunk Terminal TUI; 1-click MCP auto-installer for Claude & Cursor. |
| **v6.3** | *Prana* | Transparent Memory Gateway (`http://127.0.0.1:7332/v1`) with JIT context injection and passive decision harvesting. |
| **v6.5** | *Sutra-Baddha* | AST-aware code-level semantic anchoring linking `.ods` rows to code symbols; architectural drift CI gate. |
| **v6.6** | *Vichara* | Cognitive Drift engine; counterfactual failure simulation; pairwise contradiction matrix. |
| **v7.0** | *Mandala* | Git-native team memory mesh (`.openyantra/mesh/mesh.jsonl`); Swarm SoulMatrix persona partitioning (`@architect`, `@coder`, etc.). |
| **v7.1** | *Atlas* | **Agent Memory Atlas Hardening:** Interactive/automated human review drain queues (`--drain`); topic-scoped tombstones; deterministic mesh tombstone propagation; strict lock timeouts (5.0s); cognitive MCP suite. |

---

## 9. Limitations & Future Research

1. **Distributed CRDT Reconciliation:** While Mandala successfully reconciles team git memory through line-delimited records and conflict quarantine, high-velocity real-time swarm writes will benefit from formal Conflict-Free Replicated Data Types (CRDTs).
2. **Multi-Modal Visual Anchoring:** Expanding Sutra-Baddha from source code ASTs to UI component mockups (Figma tokens, SVG node paths, canvas layers).
3. **Formal Verification:** Establishing mechanized mathematical proofs (e.g. Coq or TLA+) proving that no sequence of concurrent agent writes can violate the single-trusted-writer Mudra invariant.

---

## 10. Regional & Regulatory Compliance

By grounding persistent memory in local files governed exclusively by the end user, OpenYantra is compliant by design with major global privacy frameworks:
- **India (DPDP Act 2023):** The user acts as the sole Data Principal and Data Fiduciary; no personal data transfers to overseas cloud servers without consent.
- **European Union (GDPR & EU AI Act):** Fully satisfies the Right of Access (Art. 15), Right to Rectification (Art. 16), and Right to Erasure (Art. 17) simply by opening the spreadsheet and editing rows.
- **United States (CCPA/CPRA, HIPAA):** Healthcare and financial organizations can deploy agentic AI locally without transmitting protected health information (PHI) to third-party memory APIs.

---

## 11. Conclusion

OpenYantra addresses the personal and team AI memory crisis by returning sovereignty to the human user. By establishing an open-standard spreadsheet as the canonical ground truth, accelerating it with local SQLite WAL caching, and securing writes through the Chitragupta pattern and Raksha guard, OpenYantra bridges human transparency and machine speed.

With Version 7.1.0, the additions of the Mandala git-native team mesh, the Prana transparent gateway proxy, AST-aware code anchors, on-device neural engine sleep consolidation, and Agent Memory Atlas hardening create an auditable, unshakeable memory standard for the agentic era.

*The record exists to serve the remembered, not the recorder.*

---

## References

1. Baddeley, A. (2000). The episodic buffer: a new component of working memory? *Trends in Cognitive Sciences*, 4(11), 417-423.
2. ISO/IEC 26300:2006. *Information technology -- Open Document Format for Office Applications (OpenDocument) v1.0*. International Organization for Standardization.
3. Rao, A. S., & Georgeff, M. P. (1991). Modeling rational agents within a BDI-architecture. *Proceedings of the Second International Conference on Principles of Knowledge Representation and Reasoning*, 473-484.
4. Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333-389.
5. Tulving, E. (1972). Episodic and semantic memory. In E. Tulving & W. Donaldson (Eds.), *Organization of Memory*, 381-402. Academic Press.
6. Zeigarnik, B. (1927). Über das Behalten von erledigten und unerledigten Handlungen. *Psychologische Forschung*, 9, 1-85.

---

## Acknowledgements

OpenYantra was conceived and built by **Revanth Levaka** in Hyderabad, India.

Special appreciation to the global multi-model panel—spanning research laboratories across the United States, France, and China—whose adversarial reviews and stress tests forged the architectural rigor of the Chitragupta pattern.

Dedicated to Chitragupta—the cosmic guardian of data—whose thousands-of-years-old paradigm anticipated modern distributed ledger integrity.

*Conceived in Hyderabad. Built for humanity.*
