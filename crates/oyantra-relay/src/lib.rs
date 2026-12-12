//! Oyantra Zero-Knowledge Cloud Sync Relay
//!
//! Stores and routes opaque client-encrypted `EncryptedEnvelope` deltas with
//! monotonic per-vault `seq_id` cursors. The relay has zero access to vault keys
//! or plaintext memories.

use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use std::path::Path;
use thiserror::Error;

#[derive(Debug, Error)]
pub enum RelayError {
    #[error("Relay DB error: {0}")]
    Db(#[from] rusqlite::Error),
}

pub type Result<T> = std::result::Result<T, RelayError>;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StoredEnvelope {
    pub vault_id: String,
    pub seq_id: u64,
    pub nonce: Vec<u8>,
    pub ciphertext: Vec<u8>,
}

pub struct RelayStore {
    conn: Connection,
}

impl RelayStore {
    pub fn open(path: impl AsRef<Path>) -> Result<Self> {
        let conn = Connection::open(path)?;
        conn.pragma_update(None, "journal_mode", "WAL")?;
        conn.execute_batch(
            r#"
            CREATE TABLE IF NOT EXISTS encrypted_deltas (
                vault_id TEXT NOT NULL,
                seq_id INTEGER NOT NULL,
                nonce BLOB NOT NULL,
                ciphertext BLOB NOT NULL,
                PRIMARY KEY (vault_id, seq_id)
            );
            "#,
        )?;
        Ok(Self { conn })
    }

    /// Append an opaque encrypted delta and return its assigned monotonic `seq_id`.
    pub fn push_envelope(&mut self, vault_id: &str, nonce: &[u8], ciphertext: &[u8]) -> Result<u64> {
        let tx = self.conn.transaction()?;
        let max_seq: i64 = tx.query_row(
            "SELECT COALESCE(MAX(seq_id), 0) FROM encrypted_deltas WHERE vault_id = ?1",
            params![vault_id],
            |r| r.get(0),
        )?;
        let next_seq = (max_seq + 1) as u64;
        tx.execute(
            "INSERT INTO encrypted_deltas (vault_id, seq_id, nonce, ciphertext) VALUES (?1, ?2, ?3, ?4)",
            params![vault_id, next_seq as i64, nonce, ciphertext],
        )?;
        tx.commit()?;
        Ok(next_seq)
    }

    /// Fetch opaque encrypted deltas for `vault_id` strictly after `since_seq`.
    pub fn pull_envelopes(&self, vault_id: &str, since_seq: u64) -> Result<Vec<StoredEnvelope>> {
        let mut stmt = self.conn.prepare(
            "SELECT vault_id, seq_id, nonce, ciphertext
             FROM encrypted_deltas
             WHERE vault_id = ?1 AND seq_id > ?2
             ORDER BY seq_id ASC",
        )?;
        let rows = stmt.query_map(params![vault_id, since_seq as i64], |r| {
            let seq: i64 = r.get(1)?;
            Ok(StoredEnvelope {
                vault_id: r.get(0)?,
                seq_id: seq as u64,
                nonce: r.get(2)?,
                ciphertext: r.get(3)?,
            })
        })?;
        let mut out = Vec::new();
        for item in rows {
            out.push(item?);
        }
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn monotonic_seq_and_opaque_cursor_pull() {
        let dir = std::env::temp_dir().join(format!("oyantra_relay_test_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let mut store = RelayStore::open(dir.join("relay.db")).unwrap();

        let s1 = store.push_envelope("v1", &[1u8; 24], b"opaque-blob-1").unwrap();
        let s2 = store.push_envelope("v1", &[2u8; 24], b"opaque-blob-2").unwrap();
        assert_eq!(s1, 1);
        assert_eq!(s2, 2);

        let pulled = store.pull_envelopes("v1", 1).unwrap();
        assert_eq!(pulled.len(), 1);
        assert_eq!(pulled[0].seq_id, 2);
        assert_eq!(pulled[0].ciphertext, b"opaque-blob-2");

        let _ = std::fs::remove_dir_all(&dir);
    }
}
