use sha2::{Digest, Sha256};

/// Compute a deterministic SHA-256 Mudra seal over canonical record fields.
pub fn compute_mudra(sheet: &str, topic: &str, content: &str, author: &str, timestamp: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(sheet.as_bytes());
    hasher.update(b"|");
    hasher.update(topic.as_bytes());
    hasher.update(b"|");
    hasher.update(content.as_bytes());
    hasher.update(b"|");
    hasher.update(author.as_bytes());
    hasher.update(b"|");
    hasher.update(timestamp.as_bytes());
    let digest = hasher.finalize();
    format!("mudra:{}", hex_encode(&digest[..16]))
}

/// Verify that a stored Mudra seal matches the record contents.
pub fn verify_mudra(
    mudra: &str,
    sheet: &str,
    topic: &str,
    content: &str,
    author: &str,
    timestamp: &str,
) -> bool {
    compute_mudra(sheet, topic, content, author, timestamp) == mudra
}

fn hex_encode(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(HEX[(b >> 4) as usize] as char);
        out.push(HEX[(b & 0x0f) as usize] as char);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mudra_roundtrip_and_tamper_detection() {
        let m = compute_mudra("Beliefs", "Storage", "Markdown + SQLite WAL", "Architect", "2026-11-25T12:00:00Z");
        assert!(m.starts_with("mudra:"));
        assert!(verify_mudra(&m, "Beliefs", "Storage", "Markdown + SQLite WAL", "Architect", "2026-11-25T12:00:00Z"));
        assert!(!verify_mudra(&m, "Beliefs", "Storage", "Tampered", "Architect", "2026-11-25T12:00:00Z"));
    }
}
