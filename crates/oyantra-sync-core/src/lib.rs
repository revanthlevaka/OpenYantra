//! Oyantra Sync Core (v1.0.0)
//!
//! Shared zero-knowledge E2EE cryptography (`Argon2id` + `XChaCha20-Poly1305`)
//! and Hybrid Logical Clock (HLC) delta/tombstone merge engine used by both
//! Tauri v2 Desktop and Flutter iOS/Android via `flutter_rust_bridge`.

pub mod crypto;
pub mod sync;
pub mod team;

pub use crypto::{
    decrypt_record, derive_master_key, encrypt_record, generate_vault_dek, EncryptedEnvelope,
};
pub use sync::{merge_deltas, MergeOutcome, SyncDelta, SyncOp};
pub use team::{
    generate_member_keypair, unwrap_team_dek, wrap_team_dek, MemberPublicKey, SoulRole,
    WrappedTeamKey,
};

use thiserror::Error;

#[derive(Debug, Error)]
pub enum SyncError {
    #[error("Key derivation failed")]
    KdfFailed,
    #[error("AEAD encryption/decryption failed")]
    CryptoFailed,
    #[error("Serialization error: {0}")]
    Serde(#[from] serde_json::Error),
}

pub type Result<T> = std::result::Result<T, SyncError>;
