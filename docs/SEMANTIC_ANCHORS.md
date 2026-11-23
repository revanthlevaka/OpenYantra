# ⚓ OpenYantra Code-Level Semantic Anchoring (`@yantra`)

**Target Audience:** Developers and autonomous coding agents working on evolving codebases.  
**Version:** v6.5.0 ("Sutra-Baddha" / सूत्र-बद्ध)  
**CLI Subcommand:** `yantra anchor [scan|trace|check]`  

---

## 1. Overview & Architecture

Autonomous agents and engineers frequently make architectural decisions (e.g., *"Always use SQLite WAL mode"*, *"Cache tokens for 10 minutes"*, *"Do not bypass authentication middleware"*) that are recorded in memory systems or documentation. Over time, code evolves, functions are refactored or deleted, and decisions are superseded—leading to **architectural drift** where the code violates the team's intended invariants.

**Sutra-Baddha ("Thread-Bound")** bridges the gap between abstract spreadsheet memory (`.chitrapat.ods`) and concrete source code by introducing in-code `@yantra` semantic directives.

```mermaid
flowchart TD
    Code["Source Code File\n(# @yantra:belief('SQLite WAL Mode')\ndef init_engine(): ...)"]
    -->|"1. Scanner (AST & Regex)"| AST["AnchorScanner\n(Resolves Symbol: 'init_engine')"]
    
    AST -->|"2. Extract CodeAnchor"| Linker["AnchorLinker\n(openyantra/yantra_anchors.py)"]
    
    Linker <-->|"3. Cross-Reference Chitrapat Ground Truth"| ODS["Chitrapat (.ods)\n- Beliefs & Principles\n- Open Loops\n- Session Log Decisions\n- Tasks"]
    
    Linker -->|"4. Resolve Health Status"| Status["Status: LINKED / ORPHAN / SUPERSEDED / RESOLVED"]
    
    Status -->|"CLI Audit"| CLI["yantra anchor scan\nyantra anchor trace <symbol>\nyantra anchor check --strict"]
```

### Core Benefits:
* **AST-Aware Symbol Extraction:** In Python, the scanner traverses the AST (`ast.NodeVisitor`) to determine the exact enclosing function, class, or method symbol name (`Class.method`) for each anchor.
* **Polyglot Regex Heuristics:** In TypeScript, JavaScript, Rust, Go, C/C++, Java, Kotlin, Swift, Ruby, and SQL, the scanner detects function/class declarations directly adjacent to comments.
* **Superseded Belief Guard:** Detects when code relies on a foundational belief that was superseded in a later session (preventing zombie architecture).
* **Closed Loop Deprecation:** Flags when code still carries `@yantra:loop(...)` annotations for open loops that were already marked resolved in memory.
* **CI Quality Gate:** Run `yantra anchor check --strict` in your CI pipeline to prevent orphaned or deprecated architectural directives from entering `main`.

---

## 2. In-Code Directive Syntax

Directives can be placed in single-line comments, block comments, or docstrings:

### Supported Directive Kinds:
| Directive | Target Memory Sheet | Example |
|---|---|---|
| `@yantra:belief(...)` | `🧠 Beliefs` | `# @yantra:belief("SQLite WAL Mode")` |
| `@yantra:loop(...)` | `🔓 Open Loops` | `// @yantra:loop("Optimize cache read latency")` |
| `@yantra:decision(...)` | `📅 Session Log` | `# @yantra:decision("Zero external network telemetry")` |
| `@yantra:task(...)` | `✅ Tasks` | `// @yantra:task("Refactor SQLite lock")` |

### Polyglot Syntax Examples:

#### Python
```python
# @yantra:belief("SQLite WAL Mode")
class SQLiteConnectionPool:
    """Manages connection lifecycles."""

    # @yantra:loop("optimize-query-latency")
    def acquire(self):
        # @yantra:decision("pool-size-32")
        return self._connect()
```

#### TypeScript / JavaScript
```typescript
// @yantra:belief("zero-retention-routing")
export async function routePrompt(prompt: string): Promise<boolean> {
    // @yantra:loop("sub-5ms-latency")
    return true;
}
```

#### Rust
```rust
// @yantra:principle("local-first-only")
pub fn execute_wal() {
    // @yantra:task("verify-checksums")
}
```

#### Go
```go
// @yantra:decision("listen-unix-socket")
func StartGatewayListener(socketPath string) error {
    return nil
}
```

---

## 3. CLI Commands

### 1. Scan Repository Anchors (`yantra anchor scan`)
Recursively scans the codebase, resolves AST symbols, and prints a formatted terminal summary:
```bash
yantra anchor scan
```

**Example Output:**
```text
===========================================================================
  ☸ OpenYantra Code-Level Semantic Anchoring (@yantra)
===========================================================================
  Scanned: 42 files, 8,920 lines | Total Anchors: 14
  Status:  11 Linked | 1 Orphan | 1 Superseded | 1 Stale/Resolved

  Location                           Symbol               Kind      Identifier             Status
  ---------------------------------- -------------------- --------- ---------------------- ----------
  openyantra/proxy.py:12             -                    decision  zero-telemetry-guard   LINKED
  openyantra/yantra_sqlite.py:45     SyncEngine.connect   belief    sqlite-wal-only        LINKED
  services/cache.py:88               read_cache           loop      optimize-read-latency  RESOLVED
  services/auth.py:112               validate_bearer      belief    stateless-tokens       SUPERSEDED
  services/billing.py:14             init_gateway         loop      phantom-loop           ORPHAN
```

To output machine-readable JSON for tooling or editor plugins:
```bash
yantra anchor scan --json
```

---

### 2. Trace Symbol Provenance (`yantra anchor trace`)
Inspects the full memory provenance, architectural decisions, and open loops linked to a symbol, file, or topic:
```bash
yantra anchor trace SyncEngine
# Or trace by topic:
yantra anchor trace "sqlite-wal-only"
```

**Example Output:**
```text
===========================================================================
  ☸ OpenYantra Anchor Trace: 'SyncEngine'
===========================================================================

  • Location:   openyantra/yantra_sqlite.py:45
    Symbol:     SyncEngine.connect
    Directive:  @yantra:belief(sqlite-wal-only)
    Status:     LINKED
    Provenance: Active belief (Confidence: High)
    Chitrapat:  {'Topic': 'SQLite WAL Mode', 'Position': 'Always use WAL mode', 'Importance': 8}
```

---

### 3. Verify Code Integrity & CI Gate (`yantra anchor check`)
Verifies that all codebase `@yantra` directives are valid, non-orphaned, and reference active (non-superseded) architectural principles:
```bash
yantra anchor check
```

To fail with a non-zero exit code if warnings exist (ideal for GitHub Actions):
```bash
yantra anchor check --strict
```
