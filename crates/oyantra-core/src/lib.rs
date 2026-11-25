//! Oyantra Core Engine (v1.0.0)
//!
//! Combines Obsidian-grade local-first Markdown PKM (YAML frontmatter,
//! `[[wikilinks]]`, backlinks, Daily Notes) with Chitragupta's single-writer
//! governed AI memory ledger, SHA-256 Mudra seals, Raksha secret redaction,
//! and sub-millisecond SQLite WAL storage.

pub mod db;
pub mod export;
pub mod mudra;
pub mod nidra;
pub mod raksha;
pub mod vault;

pub use db::{
    GraphEdge, GraphSnapshot, HealthSummary, LifecycleState, MemoryRecord, OyantraDb, SearchResult,
};
pub use export::export_to_ods;
pub use mudra::{compute_mudra, verify_mudra};
pub use nidra::{detect_default_provider, run_nidra_dream, AiProvider, DreamReport, ProviderStatus};
pub use raksha::{RakshaVerdict, ThreatLevel, inspect_and_redact};
pub use vault::{MarkdownNote, NoteFrontmatter, VaultEngine};

use thiserror::Error;

#[derive(Debug, Error)]
pub enum OyantraError {
    #[error("Database error: {0}")]
    Db(#[from] rusqlite::Error),
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("YAML frontmatter error: {0}")]
    Yaml(#[from] serde_yaml::Error),
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),
    #[error("Raksha blocked write: {0}")]
    SecurityBlocked(String),
    #[error("Tombstone conflict: {0}")]
    TombstoneConflict(String),
}

pub type Result<T> = std::result::Result<T, OyantraError>;
