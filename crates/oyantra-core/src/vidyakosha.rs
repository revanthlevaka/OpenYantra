use crate::db::{MemoryRecord, OyantraDb, SearchResult};
use crate::Result;
use std::collections::{HashMap, HashSet};

fn tokenize(text: &str) -> HashSet<String> {
    text.split(|c: char| !c.is_alphanumeric() && c != '_' && c != '-')
        .filter(|w| w.len() >= 2)
        .map(|w| w.to_lowercase())
        .collect()
}

/// Zero-retention Apical Arbor subspace router: projects prompt tokens against
/// sheet centroids to activate only the top-k relevant memory sheets in <1ms.
pub fn route_prompt(prompt: &str, top_k: usize) -> Vec<String> {
    let tokens = tokenize(prompt);
    let centroids: [(&str, &[&str]); 6] = [
        ("Beliefs", &["architecture", "always", "never", "invariant", "rule", "database", "sqlite", "wal", "privacy", "local", "security"]),
        ("Open Loops", &["unresolved", "todo", "pending", "question", "blocked", "wait", "follow", "investigate", "loop", "bug"]),
        ("Tasks", &["task", "fix", "implement", "build", "test", "deploy", "refactor", "write", "add", "update"]),
        ("Projects", &["project", "repo", "milestone", "roadmap", "tauri", "flutter", "rust", "desktop", "mobile", "sync"]),
        ("People", &["person", "team", "user", "client", "lead", "collaborator", "review", "meeting", "email"]),
        ("Preferences", &["prefer", "style", "theme", "dark", "light", "editor", "format", "convention", "language"]),
    ];

    let mut scored: Vec<(&str, usize)> = centroids
        .iter()
        .map(|(sheet, keywords)| {
            let hits = keywords.iter().filter(|k| tokens.contains(**k)).count();
            (*sheet, hits)
        })
        .collect();

    scored.sort_by(|a, b| b.1.cmp(&a.1));
    let mut selected: Vec<String> = scored
        .into_iter()
        .filter(|(_, hits)| *hits > 0)
        .take(top_k.max(1))
        .map(|(s, _)| s.to_string())
        .collect();

    if selected.is_empty() {
        selected = vec!["Beliefs".to_string(), "Open Loops".to_string()];
    }
    selected
}

/// VidyaKosha hybrid BM25-style keyword + importance-weighted retrieval over active memories.
pub fn hybrid_search(db: &OyantraDb, query: &str, top_k: usize) -> Result<Vec<SearchResult>> {
    let q_tokens = tokenize(query);
    if q_tokens.is_empty() {
        return Ok(Vec::new());
    }
    let all = db.list_all_active()?;
    let mut doc_freq: HashMap<String, usize> = HashMap::new();
    let doc_tokens: Vec<(MemoryRecord, HashSet<String>)> = all
        .into_iter()
        .map(|rec| {
            let combined = format!("{} {} {}", rec.sheet, rec.topic, rec.content);
            let toks = tokenize(&combined);
            for t in &toks {
                *doc_freq.entry(t.clone()).or_insert(0) += 1;
            }
            (rec, toks)
        })
        .collect();

    let n = doc_tokens.len().max(1) as f64;
    let mut results = Vec::new();

    for (rec, toks) in doc_tokens {
        let mut relevance = 0.0f64;
        for qt in &q_tokens {
            if toks.contains(qt) {
                let df = *doc_freq.get(qt).unwrap_or(&1) as f64;
                let idf = ((n + 1.0) / (df + 0.5)).ln().max(0.1);
                relevance += idf;
            }
        }
        if relevance > 0.0 {
            let imp_boost = 1.0 + 0.5 * (rec.importance as f64 / 10.0);
            results.push(SearchResult {
                record: rec,
                score: relevance * imp_boost,
            });
        }
    }

    results.sort_by(|a, b| b.score.partial_cmp(&a.score).unwrap_or(std::cmp::Ordering::Equal));
    results.truncate(top_k);
    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn subspace_routing_selects_relevant_sheets() {
        let sheets = route_prompt("Never disable sqlite wal architecture invariant", 2);
        assert!(sheets.contains(&"Beliefs".to_string()));
    }
}
