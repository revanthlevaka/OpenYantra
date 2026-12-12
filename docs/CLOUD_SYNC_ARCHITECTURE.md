# Oyantra Zero-Knowledge Cloud Sync & Cross-Platform Client Architecture

**Product:** Oyantra (Local-First Markdown PKM + Governed AI Agent Memory)  
**Business Model:** Free Desktop App (Tauri v2) + Paid Zero-Knowledge E2EE Cloud Sync (Desktop $\leftrightarrow$ Flutter iOS & Android $\leftrightarrow$ Team Vaults)  
**Target Stack:** Shared Rust Core (`oyantra-sync-core`) + Tauri v2 (Desktop) + Flutter (iOS & Android) + Stateless E2EE Sync Relay  
**Status:** Data-Room Technical Specification (Post-v1.0.0)

---

## 1. Canonical Storage Model: Markdown Vault + SQLite WAL (with `.ods` Export)

1. **Primary Workspace (`Vault/*.md`):** Plain Markdown files with YAML frontmatter (`mudra`, `confidence`, `importance`, `status`, `tags`, `updated_at`), giving users full Obsidian-grade portability, `[[wikilinks]]`, backlinks, and daily notes.
2. **High-Speed Index (`oyantra.db`):** Local SQLite in WAL mode (`<1ms` reads) powering VidyaKosha search, Sutradhar knowledge graph edges, MCP tools for Cursor/Claude Desktop, and the Prana Memory Gateway.
3. **Canonical Compliance Export (`chitrapat.ods`):** 1-click / background ISO/IEC 26300 `.ods` generation for LibreOffice spreadsheet inspection and audit compliance.

---

## 2. Delta Sync Protocol (Not Binary File Sync)

Raw binary syncing of `.ods` or `.db` files breaks under concurrent multi-device writes (e.g., mobile quick capture while desktop Cursor writes via MCP).

Oyantra Cloud Sync instead extends the deterministic record/tombstone model from `yantra_mesh`:

- **Unit of Sync:** Encrypted, signed per-note and per-row **Delta Operations** (`Karma-Lekha` upserts, Markdown note patches, and `[TOMBSTONE]` soft-deletions), keyed by `(vault_id, entity_id, hlc_timestamp, device_id, mudra)`.
- **Conflict Resolution:** Hybrid Logical Clock (HLC) ordering with **deterministic tombstone precedence**. True concurrent edits on the same `Belief` or note route to `Corrections` for one-swipe human review rather than silent overwrites.

---

## 3. Shared Rust Core (`oyantra-sync-core`)

All encryption, key derivation, SQLite WAL indexing, and merge logic live in a single Rust crate shared across Desktop and Mobile:

```text
                +----------------------------------------+
                |        oyantra-sync-core (Rust)        |
                |  - Argon2id + XChaCha20-Poly1305 AEAD  |
                |  - Markdown Frontmatter + HLC Merge    |
                |  - SQLite WAL Local Store (rusqlite)   |
                |  - WebSocket / HTTPS Delta Transport   |
                +-------------------+--------------------+
                                    |
          +-------------------------+-------------------------+
          | (Native Rust Crate)                               | (flutter_rust_bridge FFI)
          v                                                   v
+-------------------+                               +-------------------+
|  Tauri v2 Desktop |                               |  Flutter Mobile   |
|  (Free Local App) |                               |   iOS & Android   |
|  - Live MD Editor |                               |  - Share/Voice In |
|  - Graph & Daily  |                               |  - Morning Push   |
|  - Global HUD     |                               |  - Swipe Drain    |
+---------+---------+                               +-------------------+
          | (Shared Local SQLite WAL: oyantra.db)
          v
+-------------------+
| CLI / MCP / Proxy |
| Cursor / Claude   |
+-------------------+
```

---

## 4. Zero-Knowledge End-to-End Encryption (E2EE)

| Layer | Primitive | Purpose |
|---|---|---|
| **Passphrase KDF** | `Argon2id` | Derives 256-bit Master Key from user passphrase / 24-word recovery key |
| **Key Wrapping** | `XChaCha20-Poly1305` (or AES-256-GCM) | Master Key wraps a random 256-bit Vault Data Encryption Key (DEK) for instant passphrase rotation & team sharing |
| **Record Encryption** | `XChaCha20-Poly1305` AEAD | Encrypts each delta payload client-side; AAD binds `(vault_id, seq_id, entity_type)` to prevent server tampering or replay |
| **Team Vaults** | `X25519` + Envelope Encryption | Per-member public keys wrap the shared Team DEK without server access to plaintext |
| **Device Key Storage** | OS Keychain / Keystore / Passkey PRF | Biometric unlock without re-entering recovery phrase |

**Zero-Knowledge Guarantee:** The Cloud Sync server only ever receives and stores `(vault_id, seq_id, ciphertext, nonce, auth_tag, size_bytes)`. Plaintext notes, memories, embeddings, and `.ods` exports never leave user devices unencrypted.

---

## 5. Free Desktop App vs. Paid Cloud Tier

### Oyantra Desktop (Tauri v2 — Free Forever Local-First)
- **Obsidian-Class PKM:** Live-Preview Markdown editor, `[[Wikilinks]]`, backlinks panel, Sutradhar interactive Knowledge Graph, Daily Notes + Morning Briefing, split panes, command palette (`Cmd+K` / `Cmd+Shift+Y`).
- **Full Oyantra AI Memory:** Chitragupta single-writer ledger, Raksha secret redaction & quarantine, VidyaKosha search, MCP server for Claude/Cursor, Prana Gateway proxy, Nidra offline sleep consolidation, Semantic Code Anchors, Cognitive Drift, and 1-click `.ods` export.
- *(Phase 2)* Canvas infinite whiteboard & plugin/theme API.

### Paid Cloud Tier (Subscription — Pricing TBD)
- **Cross-Device E2EE Sync:** Real-time encrypted sync across macOS, Windows, Linux, iOS, and Android.
- **Flutter Mobile Companion (iOS & Android):**
  1. **1-Tap & Voice Quick Capture:** OS Share Sheet + Action Button / Lock-Screen Widget $\rightarrow$ encrypted $\rightarrow$ synced to desktop Cursor/Claude in `<2s`.
  2. **Morning Briefing Push:** Local scheduled notification summarizing urgent Open Loops (`TTL` countdown) and Cognitive Drift warnings.
  3. **Swipe Review Drain:** Tinder-style swipe triage for pending `Corrections` and `Quarantine` items.
  4. **1-Tap Copy Context:** Copies pruned Sutra context to clipboard for mobile Claude / ChatGPT apps.
- **Cloud Team Vaults:** Shared encrypted vaults with SoulMatrix personas (`@architect`, `@coder`, `@tester`, etc.).
