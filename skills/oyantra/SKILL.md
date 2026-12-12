---
name: oyantra
description: Accountable local-first cognitive memory for coding and research agents. Teaches agents when to query, record beliefs, track open loops, detect drift, and consolidate memory alongside Obsidian vaults.
---

# OpenYantra Cognitive Memory Skill

Use **OpenYantra** as your structured, accountable memory ledger alongside your local files or Obsidian vault.
Obsidian connectors read/write Markdown, Bases, and Canvas files; **OpenYantra** tracks verified beliefs, open loops, drift/contradictions, and cross-tool context in a local SQLite WAL + `.ods` ledger.

## When to Call OpenYantra Tools

1. **Session Start / Task Switch (`oyantra_context` / `oyantra_search`)**
   - Always retrieve active project beliefs, open loops, and recent decisions before proposing architecture changes or editing core files.
   - Use `yantra route "<prompt>"` or MCP `oyantra_search` for sub-millisecond recall without bloating context.

2. **Recording Decisions & Preferences (`oyantra_believe` / `yantra believe`)**
   - Record durable architectural rules, stack choices, and user preferences with explicit confidence and provenance.
   - Do **not** store ephemeral scratchpad text or raw secrets (OpenYantra's Raksha redactor automatically strips credentials).

3. **Tracking Unfinished Work (`oyantra_open_loop` / `oyantra_resolve_open_loop`)**
   - When deferring a task, bug, or follow-up across sessions, log an **Open Loop** with priority and project link.
   - Resolve the loop as soon as it is fixed, committed, or checked off in Obsidian (`- [x]`).

4. **Preventing Context Regression (`yantra drift` / `yantra dream`)**
   - Run `drift` when a new decision conflicts with an earlier belief or reverted commit.
   - Run `dream` (Nidra) to cluster daily sessions, auto-close resolved loops, and promote recurring preferences.

## Working Alongside Obsidian Connectors

- Keep long-form notes, diagrams, `.base` views, and `.canvas` boards in your Obsidian vault.
- Use `yantra vault sync <vault_dir>` or `yantra vault watch <vault_dir>` so checked-off tasks (`- [x]`) and `Inbox.md` notes automatically sync into OpenYantra's ledger, and structured beliefs/projects export cleanly as `Oyantra.base` and `Knowledge Map.canvas`.
