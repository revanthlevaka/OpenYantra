# 🚀 Getting Started with OpenYantra

**The Sovereign, Local-First AI Memory Machine**  
*Inspired by Chitragupta (चित्रगुप्त), Hindu God of Data*

Welcome to OpenYantra! This guide takes you from zero to full persistent memory across **Cursor, Claude Code, Claude Desktop, VS Code, and terminal coding swarms** in under five minutes.

---

## 1. Mental Model: Why OpenYantra?

Every time you open a new conversation in Claude, Cursor, or ChatGPT, your agent wakes up with **complete session amnesia**. It forgets yesterday's architectural decisions, project constraints, and what you were debugging before you shut your laptop. Hand-kept `NOTES.md` files grow unreadable, while cloud-hosted vector databases (Pinecone, SaaS memory platforms) compromise privacy, incur monthly subscription bills, and leak sensitive API keys to third parties.

OpenYantra solves this with a **local-first, zero-cloud architecture**:
- **Single Source of Truth (`chitrapat.ods`):** An open-standard ISO/IEC 26300 spreadsheet you can open, inspect, and edit directly in LibreOffice or Microsoft Excel.
- **Sub-Millisecond Concurrency (SQLite WAL):** Setu syncs `.ods` into a local SQLite Write-Ahead Log cache for `< 3ms` read latency across editors.
- **Zero-Retention Routing (VidyaKosha):** Uses semantic centroid projection to inject only the relevant beliefs, open loops, and project milestones into your prompt—cutting token bloat by up to 52%.
- **Bi-Directional Freedom:** Obsidian Markdown sync, global OS floating HUD (`Cmd+Shift+Y`), Ambient OS menu bar tray, and Git-native team memory mesh.

```mermaid
flowchart LR
    subgraph Editors ["AI Editors & Swarms"]
        Cursor["Cursor"]
        ClaudeCode["Claude Code"]
        ClaudeDesktop["Claude Desktop"]
        Swarms["Subagent Swarms\n(@coder, @tester)"]
    end

    subgraph Interfaces ["Access Gateways"]
        Proxy["Gateway Proxy\n(:7332/v1)"]
        MCP["Model Context Protocol\n(MCP Server)"]
        HUD["Desktop HUD\n(Cmd+Shift+Y)"]
        Tray["Ambient Menubar\n(yantra menubar)"]
    end

    subgraph CoreEngine ["OpenYantra Engine"]
        Chitra["Chitrapat (.ods)\nGround Truth"]
        SQLite["SQLite WAL\n(<3ms Read Cache)"]
        Nidra["Nidra Sleep Engine\n(Apple Silicon ANE / Ollama)"]
        Mesh["Team Memory Mesh\n(.openyantra/mesh/)"]
    end

    Cursor --> Proxy
    ClaudeCode --> Proxy
    ClaudeDesktop --> MCP
    Swarms --> Mesh
    Proxy --> SQLite
    MCP --> SQLite
    HUD --> SQLite
    Tray --> SQLite
    SQLite <--> Chitra
    Nidra --> SQLite
```

---

## 2. System Requirements & Prerequisites

OpenYantra runs anywhere modern Python runs:

| Component | Minimum Requirement | Recommended |
| :--- | :--- | :--- |
| **Python** | Python 3.9+ | Python 3.11 or 3.12 |
| **Operating Systems** | macOS (Intel / Apple Silicon), Linux (Ubuntu, Debian, Fedora, Arch), Windows 10/11 (PowerShell or WSL2) | macOS Sonoma / Sequoia (Apple Silicon) or Linux |
| **Local Inference (Optional)** | Built-in heuristics require zero external tools | macOS built-in Apple Foundation Model (`/usr/bin/fm`) or [Ollama](https://ollama.ai) (`llama3.2`) |
| **Spreadsheet Viewer (Optional)** | LibreOffice Calc (Free & Open Source) or Excel | LibreOffice 7.0+ |

---

## 3. Installation Paths

### Method A: Recommended Installation (Pip)

Install the full OpenYantra suite with all capabilities (MCP, Web UI, Obsidian sync, and desktop integration):

```bash
pip install "openyantra[full]"
```

For a minimal headless server or CI runner setup:
```bash
pip install openyantra
```

### Method B: Isolated Global CLI Installation (Pipx)

If you prefer keeping CLI tools isolated from your system Python environment:

```bash
pipx install "openyantra[full]"
```

### Method C: Developer / Source Setup

To contribute or run from the bleeding-edge source:

```bash
git clone https://github.com/revanthlevaka/OpenYantra.git
cd OpenYantra
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[full]"
```

### Verify Your Environment

Run system diagnostics to ensure dependencies and platform bindings are ready:

```bash
yantra doctor
```

---

## 4. First 5 Minutes: The Zero-to-Hero Walkthrough

### Step 1: Bootstrap Your Living Memory Bank

Run the interactive interview to create your personal `chitrapat.ods`:

```bash
yantra bootstrap
```

Chitragupta will ask 12 quick questions about:
- Your name, occupation, and primary programming languages.
- Current active projects and next immediate milestones.
- Foundational architectural beliefs and coding principles (e.g. *"Always use SQLite WAL mode"*, *"Write unit tests before code"*).
- Key collaborators and open loops you are tracking.

Your ground-truth workbook `chitrapat.ods` is created immediately.

### Step 2: Check Your Morning Briefing

Every morning before starting work, generate an executive digest of active milestones, open loops, and cognitive alerts:

```bash
yantra morning
```

### Step 3: Quick Capture Thoughts and Inboxes

Whenever you have an idea, task, or realization during your day:

```bash
yantra inbox "Evaluate migrating gateway proxy from uvicorn to hypercorn #infra"
```

OpenYantra saves it to your `Inbox` sheet and automatically routes it to projects and tasks during sleep consolidation.

### Step 4: Inspect Unresolved Open Loops (Anishtha)

View lingering questions and unresolved technical decisions:

```bash
yantra loops
```

### Step 5: Explore Your Memory Statistics

```bash
yantra stats
```

---

## 5. Connecting Your AI Coding Editors

OpenYantra connects to your AI editors in four distinct ways:

### 🌟 Mode 1: Transparent Memory Gateway (`yantra proxy`) — Recommended for Cursor, Claude Code, Cline & Aider

The gateway acts as a local proxy between your editor and upstream LLMs (OpenAI, Anthropic, OpenRouter, Ollama). It automatically retrieves relevant architectural decisions and injects them into the conversation context window with **zero manual prompting**.

1. Start the gateway in your terminal:
   ```bash
   yantra proxy
   # Running on http://127.0.0.1:7332/v1
   ```
2. In **Cursor** (`Settings -> Models`):
   - Override OpenAI Base URL: `http://127.0.0.1:7332/v1`
   - API Key: Any string (or your real upstream API key)
3. In **Claude Code**:
   ```bash
   export OPENAI_BASE_URL="http://127.0.0.1:7332/v1"
   ```
4. **Passive Decision Harvesting:** The proxy automatically detects architectural decisions made during the conversation and logs them to your `Session Log` in the background.

### 🌟 Mode 2: 1-Click MCP Setup (`yantra mcp setup`) — For Claude Desktop & Cursor Composer

If you prefer tool-calling over a proxy, install the Model Context Protocol (MCP) server:

```bash
# Automatically detects and configures Claude Desktop & Cursor
yantra mcp setup --client all
```

Restart Claude Desktop or Cursor. Your agent will now have access to native tools:
- `yantra_recall`: Semantic and keyword retrieval across all sheets.
- `yantra_remember`: Add new beliefs, decisions, or project notes.
- `yantra_open_loop`: Register unresolved questions.
- `yantra_resolve_loop`: Mark items resolved.

### 🌟 Mode 3: Omnipresent Floating OS HUD (`Cmd+Shift+Y`)

Launch the native, ultra-lightweight floating HUD palette (< 15MB binary, zero Electron):

```bash
yantra desktop
```

Press `Cmd+Shift+Y` (macOS) or `Ctrl+Shift+Y` (Linux/Windows) anywhere on your system to toggle a floating Raycast-style palette directly over your editor. Type to search memories or press Enter to capture quick notes.

### 🌟 Mode 4: Ambient OS Menu Bar (`yantra menubar`)

For automatic workspace detection across repositories:

```bash
yantra menubar
```

The ambient system tray watches your active editor window (VS Code, Cursor, Windsurf, terminal). When you switch between project folders, OpenYantra automatically detects and scopes memory to that repository's local `chitrapat.ods`.

---

## 6. Advanced Daily Workflows

### 1. Autonomous Sleep & Memory Consolidation (`yantra dream`)

Mimics biological slow-wave sleep. Run this at the end of the day or as a background daemon:

```bash
# Run one consolidation cycle
yantra dream

# Run as background daemon
yantra dream --daemon --interval 60 --idle-mins 15
```

- Clusters daily session logs into high-level milestones.
- Identifies and closes resolved open loops.
- Promotes recurring habits into foundational `Beliefs & Principles`.
- Runs on-device via Apple Neural Engine (`apple-fm` on macOS 15.1+) or local Ollama.

### 2. Code-Level Semantic Anchoring (`yantra anchor`)

Directly link code in your repositories to living Chitrapat beliefs:

```python
# @yantra:belief("local-first-only")
class DatabaseConnection:
    # @yantra:task("refactor-sqlite-lock")
    def acquire(self):
        pass
```

Verify anchor integrity in CI:
```bash
yantra anchor check --strict
```

### 3. Cognitive Drift & Contradiction Resolution (`yantra drift` / `yantra resolve`)

Detect when recent session decisions contradict core architectural beliefs:

```bash
# Scan for contradictions
yantra drift scan

# Interactively resolve contradictions
yantra resolve
```

### 4. Git-Native Team Memory Mesh (`yantra mesh` / `yantra soul`)

Share architectural decisions across distributed teams and subagent swarms via Git:

```bash
# Export and commit team memory to .openyantra/mesh/
yantra mesh push -m "chore(mesh): sync Q4 architectural decisions"

# Pull and deterministically reconcile peer decisions
yantra mesh pull

# Subagent Soul Matrix: switch persona to QA tester
yantra soul --switch tester
yantra soul --context
```

---

## 7. Useful Command Cheatsheet

| Command | Action |
| :--- | :--- |
| `yantra bootstrap` | Run initial setup interview |
| `yantra morning` | Display daily morning briefing |
| `yantra inbox "text"` | Quick capture note to Inbox |
| `yantra loops` | List unresolved open loops |
| `yantra proxy` | Start transparent local memory gateway (:7332) |
| `yantra menubar` | Start ambient OS menu bar & workspace detector |
| `yantra desktop` | Launch floating HUD palette (`Cmd+Shift+Y`) |
| `yantra mcp setup` | Auto-configure Claude Desktop and Cursor |
| `yantra dream` | Run autonomous sleep memory consolidation |
| `yantra drift scan` | Scan codebase for cognitive drift and contradictions |
| `yantra resolve` | Reconcile architectural contradictions |
| `yantra mesh sync` | Bi-directional team memory mesh sync via Git |
| `yantra soul --list` | List registered subagent swarm personas |
| `yantra integrity` | Verify SHA-256 cryptographic Mudra signatures |
| `yantra doctor` | Run system and environment health checks |

---

## 8. Troubleshooting & FAQs

### Q: Where is my data stored?
Your ground-truth memory is stored in `chitrapat.ods` in your home directory or repository root. SQLite WAL caches and indexes are stored alongside it in `.openyantra/` or `.sqlite` files. No data is ever sent to external cloud servers.

### Q: What if LibreOffice is not installed?
OpenYantra creates standard OpenDocument Spreadsheets (`.ods`) using Python's pure-Python `odfpy` library. You do not need LibreOffice installed to run OpenYantra. However, LibreOffice Calc is recommended if you wish to visually inspect or edit the spreadsheet manually.

### Q: How do I backup or transfer my memory?
Because OpenYantra is local-first, backing up your memory is as simple as copying `chitrapat.ods`. You can commit it to a private Git repository, store it in an encrypted USB drive, or sync it via Git Mesh (`yantra mesh push`).

---

*Open formats only. Zero lock-in. Sovereign AI memory for everyone.*
