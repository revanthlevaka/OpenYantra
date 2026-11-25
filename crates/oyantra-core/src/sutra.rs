use crate::db::OyantraDb;
use crate::vidyakosha::{hybrid_search, route_prompt};
use crate::Result;
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompiledContext {
    pub routed_sheets: Vec<String>,
    pub packed_count: usize,
    pub approx_tokens: usize,
    pub markdown: String,
}

/// Sutra Context Compiler: prunes memories to a strict token budget using zero-retention
/// subspace routing + importance-weighted ranking (excludes tombstoned/superseded rows).
pub fn compile_context(db: &OyantraDb, query: &str, token_budget: usize) -> Result<CompiledContext> {
    let routed_sheets = route_prompt(query, 3);
    let hits = hybrid_search(db, query, 24)?;

    let mut md = String::from("### Oyantra Context\n");
    let mut approx_tokens = 4usize;
    let mut packed = 0usize;

    for hit in hits {
        let r = hit.record;
        let line = format!("- **[{}] {}**: {}\n", r.sheet, r.topic, r.content);
        let line_tokens = (line.len() / 4).max(1);
        if approx_tokens + line_tokens > token_budget {
            break;
        }
        md.push_str(&line);
        approx_tokens += line_tokens;
        packed += 1;
    }

    Ok(CompiledContext {
        routed_sheets,
        packed_count: packed,
        approx_tokens,
        markdown: md,
    })
}
