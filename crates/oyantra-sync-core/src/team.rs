use crate::{Result, SyncError};
use chacha20poly1305::{
    aead::{Aead, KeyInit, Payload},
    XChaCha20Poly1305, XNonce,
};
use rand_core::{OsRng, RngCore};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use x25519_dalek::{PublicKey, StaticSecret};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SoulRole {
    Architect,
    Coder,
    Tester,
    Security,
    Devops,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemberPublicKey {
    pub member_id: String,
    pub role: SoulRole,
    pub public_key: [u8; 32],
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WrappedTeamKey {
    pub vault_id: String,
    pub recipient_id: String,
    pub ephemeral_pub: [u8; 32],
    pub nonce: [u8; 24],
    pub wrapped_dek: Vec<u8>,
}

/// Generate a member's X25519 secret & public keypair for E2EE Team Vaults.
pub fn generate_member_keypair() -> ([u8; 32], [u8; 32]) {
    let mut sk_bytes = [0u8; 32];
    OsRng.fill_bytes(&mut sk_bytes);
    let sk = StaticSecret::from(sk_bytes);
    let pk = PublicKey::from(&sk);
    (sk_bytes, *pk.as_bytes())
}

fn derive_shared_kek(secret_bytes: &[u8; 32], peer_pub_bytes: &[u8; 32], vault_id: &str) -> [u8; 32] {
    let sk = StaticSecret::from(*secret_bytes);
    let pk = PublicKey::from(*peer_pub_bytes);
    let shared = sk.diffie_hellman(&pk);
    let mut hasher = Sha256::new();
    hasher.update(shared.as_bytes());
    hasher.update(b"|oyantra-team-kek|");
    hasher.update(vault_id.as_bytes());
    let digest = hasher.finalize();
    let mut kek = [0u8; 32];
    kek.copy_from_slice(&digest);
    kek
}

/// Wrap a Team Vault DEK for a specific teammate using ephemeral X25519 + XChaCha20-Poly1305.
pub fn wrap_team_dek(
    team_dek: &[u8; 32],
    vault_id: &str,
    recipient: &MemberPublicKey,
) -> Result<WrappedTeamKey> {
    let (eph_sk, eph_pk) = generate_member_keypair();
    let kek = derive_shared_kek(&eph_sk, &recipient.public_key, vault_id);
    let cipher = XChaCha20Poly1305::new((&kek).into());
    let mut nonce_bytes = [0u8; 24];
    OsRng.fill_bytes(&mut nonce_bytes);

    let wrapped_dek = cipher
        .encrypt(
            XNonce::from_slice(&nonce_bytes),
            Payload {
                msg: team_dek,
                aad: vault_id.as_bytes(),
            },
        )
        .map_err(|_| SyncError::CryptoFailed)?;

    Ok(WrappedTeamKey {
        vault_id: vault_id.to_string(),
        recipient_id: recipient.member_id.clone(),
        ephemeral_pub: eph_pk,
        nonce: nonce_bytes,
        wrapped_dek,
    })
}

/// Unwrap a Team Vault DEK using the recipient member's private X25519 key.
pub fn unwrap_team_dek(recipient_sk: &[u8; 32], wrapped: &WrappedTeamKey) -> Result<[u8; 32]> {
    let kek = derive_shared_kek(recipient_sk, &wrapped.ephemeral_pub, &wrapped.vault_id);
    let cipher = XChaCha20Poly1305::new((&kek).into());
    let pt = cipher
        .decrypt(
            XNonce::from_slice(&wrapped.nonce),
            Payload {
                msg: &wrapped.wrapped_dek,
                aad: wrapped.vault_id.as_bytes(),
            },
        )
        .map_err(|_| SyncError::CryptoFailed)?;
    if pt.len() != 32 {
        return Err(SyncError::CryptoFailed);
    }
    let mut dek = [0u8; 32];
    dek.copy_from_slice(&pt);
    Ok(dek)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::crypto::{decrypt_record, encrypt_record, generate_vault_dek};

    #[test]
    fn team_member_wraps_and_unwraps_shared_dek_for_e2ee_sync() {
        let team_dek = generate_vault_dek();
        let (coder_sk, coder_pk) = generate_member_keypair();
        let coder = MemberPublicKey {
            member_id: "coder-1".into(),
            role: SoulRole::Coder,
            public_key: coder_pk,
        };

        let envelope_key = wrap_team_dek(&team_dek, "team-vault-alpha", &coder).unwrap();
        let unwrapped = unwrap_team_dek(&coder_sk, &envelope_key).unwrap();
        assert_eq!(unwrapped, team_dek);

        let ct = encrypt_record(&team_dek, "team-vault-alpha", 1, b"Shared team belief").unwrap();
        let pt = decrypt_record(&unwrapped, &ct).unwrap();
        assert_eq!(pt, b"Shared team belief");
    }
}
