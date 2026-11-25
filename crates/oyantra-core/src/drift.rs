use crate::db::{MemoryRecord, OyantraDb};
use crate::Result;
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Contradiction {
    pub severity: String,
    pub topic_a: String,
    pub topic_b: String,
    pub reason: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DriftReport {
    pub scanned_records: usize,
    pub contradictions: Vec<Contradiction>,
}

const FORBIDDEN_INVARIANTS: &[&str] = &[
    "mandatory cloud sync",
    "cloud-only storage",
    "transmit raw memory to third party",
    "disable wal",
];

/// Nidra-Vichara Cognitive Drift Engine: detects architectural invariant violations
/// and pairwise polarity clashes (`always` vs `never`) across active memories.
pub fn analyze_drift(db: &OyantraDb) -> Result<DriftReport> {
    let records = db.list_all_active()?;
    let mut contradictions = Vec::new();

    for r in &records {
        let low = r.content.to_lowercase();
        for inv in FORBIDDEN_INVARIANTS {
            if low.contains(inv) {
                contradictions.push(Contradiction {
                    severity: "HIGH".into(),
                    topic_a: r.topic.clone(),
                    topic_b: "Core Privacy & Local-First Invariant".into(),
                    reason: format!("Violates architectural invariant: '{inv}'"),
                });
            }
        }
    }

    // Pairwise polarity check across records sharing a topic or key noun
    for i in 0..records.len() {
        for j in (i + 1)..records.len() {
            let a = &records[i];
            let b = &records[j];
            if a.topic.eq_ignore_ascii_case(&b.topic) && has_polarity_clash(a, b) {
                contradictions.push(Contradiction {
                    severity: "MEDIUM".into(),
                    topic_a: a.topic.clone(),
                    topic_b: b.topic.clone(),
                    reason: format!("Conflicting directives ('always' vs 'never') on '{}'", a.topic),
                });
            }
        }
    }

    Ok(DriftReport {
        scanned_records: records.len(),
        contradictions,
    })
}

fn has_polarity_clash(a: &MemoryRecord, b: &MemoryRecord) -> bool {
    let al = a.content.to_lowercase();
    let bl = b.content.to_lowercase();
    (al.contains("always") && bl.contains("never"))
        || (al.contains("never") && bl.contains("always"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_invariant_violation_and_polarity_clash() {
        let dir = std::env::temp_dir().join(format!("oyantra_drift_test_{}", uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&dir).unwrap();
        let db = OyantraDb::open(dir.join("oyantra.db")).unwrap();

        db.write_memory("Beliefs", "Sync", "Enable mandatory cloud sync for all notes", "Agent", 8, false)
            .unwrap();
        db.write_memory("Beliefs", "WAL", "Always use SQLite WAL", "User", 9, true)
            .unwrap();
        db.write_memory("Beliefs", "WAL", "Never use SQLite WAL", "Agent", 5, false)
            .unwrap();

        let report = analyze_drift(&db).unwrap();
        assert_eq!(report.contradictions.len(), 2);

        let _ = std::fs::remove_dir_all(&dir);
    }
}
