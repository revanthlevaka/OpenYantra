use crate::{Result, SyncError};
use argon2::Argon2;
use chacha20poly1305::{
    aead::{Aead, KeyInit, Payload},
    XChaCha20Poly1305, XNonce,
};
use rand_core::{OsRng, RngCore};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EncryptedEnvelope {
    pub vault_id: String,
    pub seq_id: u64,
    pub nonce: [u8; 24],
    pub ciphertext: Vec<u8>,
}

/// Derive a 256-bit Master Key from user passphrase + salt using Argon2id.
pub fn derive_master_key(passphrase: &[u8], salt: &[u8]) -> Result<[u8; 32]> {
    let mut key = [0u8; 32];
    Argon2::default()
        .hash_password_into(passphrase, salt, &mut key)
        .map_err(|_| SyncError::KdfFailed)?;
    Ok(key)
}

/// Generate a fresh random 256-bit Vault Data Encryption Key (DEK).
pub fn generate_vault_dek() -> [u8; 32] {
    let mut dek = [0u8; 32];
    OsRng.fill_bytes(&mut dek);
    dek
}

/// Encrypt a sync delta payload client-side with XChaCha20-Poly1305 and AAD binding.
pub fn encrypt_record(
    dek: &[u8; 32],
    vault_id: &str,
    seq_id: u64,
    plaintext: &[u8],
) -> Result<EncryptedEnvelope> {
    let cipher = XChaCha20Poly1305::new(dek.into());
    let mut nonce_bytes = [0u8; 24];
    OsRng.fill_bytes(&mut nonce_bytes);
    let nonce = XNonce::from_slice(&nonce_bytes);
    let aad = format!("{vault_id}:{seq_id}");

    let ciphertext = cipher
        .encrypt(
            nonce,
            Payload {
                msg: plaintext,
                aad: aad.as_bytes(),
            },
        )
        .map_err(|_| SyncError::CryptoFailed)?;

    Ok(EncryptedEnvelope {
        vault_id: vault_id.to_string(),
        seq_id,
        nonce: nonce_bytes,
        ciphertext,
    })
}

/// Decrypt an incoming E2EE envelope verifying vault_id + seq_id AAD integrity.
pub fn decrypt_record(dek: &[u8; 32], env: &EncryptedEnvelope) -> Result<Vec<u8>> {
    let cipher = XChaCha20Poly1305::new(dek.into());
    let nonce = XNonce::from_slice(&env.nonce);
    let aad = format!("{}:{}", env.vault_id, env.seq_id);

    cipher
        .decrypt(
            nonce,
            Payload {
                msg: &env.ciphertext,
                aad: aad.as_bytes(),
            },
        )
        .map_err(|_| SyncError::CryptoFailed)
}
