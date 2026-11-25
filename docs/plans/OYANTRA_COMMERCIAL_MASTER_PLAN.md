# Oyantra Commercial Master Execution Plan

**Product:** Oyantra — Local-First Markdown PKM + Governed AI Agent Memory  
**Business Model:** Free Desktop App (Tauri v2) · Paid Zero-Knowledge E2EE Cloud Sync (Desktop $\leftrightarrow$ Flutter iOS & Android $\leftrightarrow$ Team Vaults)  
**Design System:** Unchanged (Mandala mark, `tokens.json` v2, `IBM Plex Mono` / `IBM Plex Sans`, 4-color gradient `#1c6fff -> #5535e0 -> #e84520 -> #f5a000`)  
**Core Principles:** Unchanged (Chitragupta single-writer, SHA-256 Mudra seals, Raksha secret redaction & quarantine, Zeigarnik Open Loops, local-first user sovereignty)

---

## Phase 1: Full Brand Transition (`OpenYantra` $\rightarrow$ `Oyantra`)
**Goal:** Completely decouple the commercial product from the legacy `OpenYantra` name across code, CLI, docs, UI, website, and branding.

- **Deliverables:**
  1. Rename Python package `openyantra/` $\rightarrow$ `oyantra/`, `.openyantra/` $\rightarrow$ `.oyantra/`, and `OPENYANTRA_*` env vars $\rightarrow$ `OYANTRA_*`.
  2. Rename public classes/symbols (`Oyantra`, `OyantraChatMessageHistory`, `OyantraRetriever`, `OyantraCrewMemory`).
  3. Update `pyproject.toml`, CI workflows, `UI/v4/*`, `website/*`, `assets/*`, `WHITEPAPER.md`, `PROTOCOL.md`, and `docs/*`.
  4. Verify zero regressions via `ruff check` and full `pytest` suite (192/192 tests).
- **Exit Gate:** 100% test pass rate, 0 `OpenYantra` references, clean subagent code review.

---

## Phase 2: Canonical Storage Shift — Markdown Vault + SQLite WAL (`.ods` Export)
**Goal:** Transition from `.ods`-first storage to an Obsidian-compatible **Markdown Vault + SQLite WAL** primary workspace, keeping `.ods` as a 1-click Audit Ledger & Compliance Export.

- **Deliverables:**
  1. **Markdown Vault Engine (`oyantra/vault_engine.py`):**
     - Plain `.md` files organized in user-owned folders (`Inbox/`, `Daily/`, `Projects/`, `Beliefs/`, `People/`, `Tasks/`, `Loops/`).
     - Structured YAML frontmatter on every note: `id`, `mudra` (SHA-256 seal), `confidence`, `importance`, `status` (`active` / `superseded` / `tombstoned`), `tags`, `updated_at`.
  2. **Bi-Directional File Watcher + SQLite WAL (`oyantra.db`):**
     - OS file watcher detects external edits (e.g., edited in VS Code/Vim) $\rightarrow$ re-signs Mudra $\rightarrow$ updates `oyantra.db` SQLite WAL + VidyaKosha index in `<5ms`.
     - AI writes via MCP / Prana Proxy pass through Chitragupta + Raksha $\rightarrow$ commit atomically to `oyantra.db` $\rightarrow$ flush clean `.md` note.
  3. **`[[Wikilinks]]` & Backlinks Indexer:**
     - Parses `[[Note]]`, `[[Note#Heading]]`, `#tags`, and `@person` mentions into Sutradhar graph tables (`edges` in `oyantra.db`).
  4. **1-Click `.ods` Compliance Export (`yantra export ods`):**
     - Generates `chitrapat.ods` on demand or in background for LibreOffice inspection and regulatory audits.
- **Exit Gate:** Zero data loss round-trip (`.md` $\leftrightarrow$ `oyantra.db` $\leftrightarrow$ `.ods`), `<1ms` MCP read latency, passing migration tests for existing `.ods` users.

---

## Phase 3: Shared Rust Core (`oyantra-sync-core`) & Zero-Knowledge E2EE
**Goal:** Build one audited Rust library powering both Tauri Desktop and Flutter Mobile with identical crypto, SQLite WAL access, and HLC delta sync.

- **Deliverables:**
  1. **Crypto Module:**
     - `Argon2id` passphrase / 24-word recovery key $\rightarrow$ 256-bit Master Key.
     - `XChaCha20-Poly1305` AEAD key wrapping (Master Key wraps random Vault DEK) and per-record encryption with AAD `(vault_id, seq_id, entity_type)`.
  2. **Delta & Tombstone Merge Engine:**
     - Hybrid Logical Clock (HLC) + deterministic `[TOMBSTONE]` precedence (preventing ghost resurrections across devices).
     - Concurrent `Belief` conflict routing to `Corrections` for human review.
  3. **Local Store & FFI:**
     - `rusqlite` WAL reader/writer matching `oyantra.db` schema.
     - `flutter_rust_bridge` bindings for iOS & Android.
- **Exit Gate:** Cross-platform Rust unit tests + property-based merge/conflict tests + zero plaintext leakage audit.

---

## Phase 4: Free Oyantra Desktop App (Tauri v2 — Obsidian PKM + AI Memory)
**Goal:** Ship a ~10–15MB native desktop app (macOS, Windows, Linux) that is **free forever for local use**, combining Obsidian-class PKM UX with Oyantra's AI memory engine.

- **Deliverables:**
  1. **Tauri v2 Shell:** Native system tray, global hotkey Floating HUD (`Cmd+Shift+Y` / `Ctrl+Shift+Y`), standalone installer (`.dmg`, `.msi`, `.AppImage`) requiring zero Python setup for end-users, while seamlessly sharing `oyantra.db` with the Python CLI/MCP server when installed.
  2. **Obsidian PKM Workspace:**
     - **Live-Preview Markdown Editor** (headings, callouts, checklists, code blocks, `#tags`, split panes).
     - **`[[Wikilinks]]` & Backlinks Panel** (auto-links notes, projects, people, beliefs).
     - **Interactive Sutradhar Knowledge Graph** (weighted by Sutra node importance).
     - **Daily Notes + Morning Briefing** (auto-creates daily note populated with urgent Open Loops, overdue tasks, and Nidra sleep summaries).
     - **Command Palette (`Cmd+K` / `Cmd+Shift+Y`)** (note switching, quick capture, semantic search, 1-click Copy Context).
  3. **Embedded AI Memory Panels:** Quarantine/Corrections review drain, Raksha status, Nidra sleep trigger, Cognitive Drift alerts, 1-click MCP setup for Cursor & Claude Desktop.
- **Exit Gate:** Signed macOS/Windows/Linux desktop builds running cleanly offline with `<15MB` binary footprint.

---

## Phase 5: Paid Cloud Sync Relay & Flutter Mobile Companion (iOS & Android)
**Goal:** Launch the **Paid Cloud Tier** connecting Desktop $\leftrightarrow$ Mobile $\leftrightarrow$ Team Vaults with zero-knowledge E2EE.

- **Deliverables:**
  1. **Stateless E2EE Cloud Sync Relay:**
     - WebSocket + HTTPS delta sync API (Rust/Go or Cloudflare Workers + Postgres metadata + S3/R2 encrypted checkpoints).
     - Subscription billing (Stripe + Apple IAP / Google Play Billing) + device quota management.
  2. **Flutter Mobile App (iOS & Android):**
     - Integrates `oyantra-sync-core` via `flutter_rust_bridge` + local SQLite.
     - **1-Tap & Voice-to-Inbox Capture:** OS Share Sheet, iOS Action Button / Lock-Screen Widget $\rightarrow$ encrypted $\rightarrow$ synced to desktop Cursor/Claude in `<2s`.
     - **Morning Briefing Push:** Daily scheduled local notification for urgent Open Loops & Cognitive Drift warnings.
     - **Swipe Review Drain:** Tinder-style swipe right/left to approve/reject `Corrections` and `Quarantine` items.
     - **1-Tap Copy Context:** Copies pruned Sutra context to clipboard for mobile Claude / ChatGPT apps.
- **Exit Gate:** End-to-end encrypted sync verified between macOS Tauri Desktop and iOS/Android Flutter builds in `<2s`, App Store / Play Store TestFlight ready.

---

## Phase 6: Ecosystem Expansion (Canvas, Plugins & Enterprise)
**Goal:** Expand PKM power-user depth and unlock high-ACV Team/Enterprise contracts.

- **Deliverables:**
  1. **Phase 6A (PKM Depth):** Infinite **Canvas / Whiteboard** view + sandboxed **Plugin & Theme API**.
  2. **Phase 6B (Team Cloud):** Shared E2EE Team Vaults via `X25519` envelope encryption + SoulMatrix persona partitioning (`@architect`, `@coder`, `@tester`, etc.).
  3. **Phase 6C (Enterprise):** PostgreSQL multi-tenant backend, SAML/SCIM SSO, SIEM audit export, air-gapped on-prem deployment, SOC 2 Type I/II & ISO 27001 readiness.
