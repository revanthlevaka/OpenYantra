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
