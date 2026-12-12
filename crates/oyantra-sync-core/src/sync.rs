use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SyncOp {
    Upsert,
    Tombstone,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SyncDelta {
    pub vault_id: String,
    pub entity_id: String,
    pub sheet: String,
    pub topic: String,
    pub content: String,
    pub op: SyncOp,
    pub hlc_ms: u64,
    pub device_id: String,
    pub mudra: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MergeOutcome {
    pub applied: Vec<SyncDelta>,
    pub conflicts: Vec<(SyncDelta, SyncDelta)>,
}

/// Deterministic HLC + Tombstone-precedence merge across multi-device sync deltas.
pub fn merge_deltas(local: &[SyncDelta], remote: &[SyncDelta]) -> MergeOutcome {
    let mut by_key: HashMap<(String, String), SyncDelta> = HashMap::new();
    let mut conflicts = Vec::new();

    for delta in local.iter().chain(remote.iter()) {
        let key = (delta.sheet.clone(), delta.topic.clone());
        match by_key.get(&key) {
            None => {
                by_key.insert(key, delta.clone());
            }
            Some(existing) => {
                // Tombstones win over equal-or-older writes
                if delta.op == SyncOp::Tombstone && delta.hlc_ms >= existing.hlc_ms {
                    by_key.insert(key, delta.clone());
                } else if existing.op == SyncOp::Tombstone && existing.hlc_ms >= delta.hlc_ms {
                    continue;
                } else if delta.hlc_ms > existing.hlc_ms {
                    by_key.insert(key, delta.clone());
                } else if delta.hlc_ms == existing.hlc_ms && delta.content != existing.content {
                    conflicts.push((existing.clone(), delta.clone()));
                }
            }
        }
    }

    MergeOutcome {
        applied: by_key.into_values().collect(),
        conflicts,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn delta(topic: &str, content: &str, op: SyncOp, hlc_ms: u64, device: &str) -> SyncDelta {
        SyncDelta {
            vault_id: "v1".into(),
            entity_id: format!("id-{topic}-{hlc_ms}"),
            sheet: "Beliefs".into(),
            topic: topic.into(),
            content: content.into(),
            op,
            hlc_ms,
            device_id: device.into(),
            mudra: "mudra:test".into(),
        }
    }

    #[test]
    fn tombstone_wins_over_older_or_equal_upsert_and_detects_conflicts() {
        let local = vec![
            delta("ORM", "Use Prisma", SyncOp::Upsert, 100, "mac"),
            delta("Cache", "Use Redis", SyncOp::Upsert, 200, "mac"),
        ];
        let remote = vec![
            delta("ORM", "[TOMBSTONE]", SyncOp::Tombstone, 100, "ios"),
            delta("Cache", "Use Memcached", SyncOp::Upsert, 200, "ios"),
        ];

        let out = merge_deltas(&local, &remote);
        assert_eq!(out.conflicts.len(), 1);
        assert_eq!(out.conflicts[0].0.topic, "Cache");

        let orm = out.applied.iter().find(|d| d.topic == "ORM").unwrap();
        assert_eq!(orm.op, SyncOp::Tombstone);
    }
}
