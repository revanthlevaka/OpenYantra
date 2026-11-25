use crate::db::OyantraDb;
use crate::Result;
use regex::Regex;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CodeAnchor {
    pub file: String,
    pub line: usize,
    pub kind: String,
    pub topic: String,
    pub status: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AnchorReport {
    pub total_anchors: usize,
    pub broken_anchors: usize,
    pub anchors: Vec<CodeAnchor>,
}

fn anchor_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r#"@yantra:(belief|loop|decision|task)\(([^)]+)\)"#).unwrap())
}

/// Sutra-Baddha Code Anchor Scanner: scans source files for `@yantra:<kind>(...)`
/// directives and flags anchors pointing to tombstoned or missing topics.
pub fn scan_anchors(root: impl AsRef<Path>, db: &OyantraDb) -> Result<AnchorReport> {
    let mut files = Vec::new();
    collect_source_files(root.as_ref(), &mut files)?;

    let active_topics: std::collections::HashSet<String> = db
        .list_all_active()?
        .into_iter()
        .map(|r| r.topic.to_lowercase())
        .collect();

    let mut anchors = Vec::new();
    let mut broken = 0usize;

    for path in files {
        let Ok(content) = fs::read_to_string(&path) else {
            continue;
        };
        let rel = path
            .strip_prefix(root.as_ref())
            .unwrap_or(&path)
            .display()
            .to_string();
        for (idx, line) in content.lines().enumerate() {
            if let Some(cap) = anchor_re().captures(line) {
                let kind = cap.get(1).map(|m| m.as_str()).unwrap_or("belief").to_string();
                let raw_arg = cap.get(2).map(|m| m.as_str()).unwrap_or("").trim();
                let topic = raw_arg.trim_matches(|c| c == '"' || c == '\'').to_string();
                let ok = active_topics.contains(&topic.to_lowercase());
                if !ok {
                    broken += 1;
                }
                anchors.push(CodeAnchor {
                    file: rel.clone(),
                    line: idx + 1,
                    kind,
                    topic,
                    status: if ok { "linked".into() } else { "unlinked".into() },
                });
            }
        }
    }

    Ok(AnchorReport {
        total_anchors: anchors.len(),
        broken_anchors: broken,
        anchors,
    })
}

fn collect_source_files(dir: &Path, out: &mut Vec<PathBuf>) -> Result<()> {
    if !dir.exists() {
        return Ok(());
    }
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let path = entry.path();
        let name = path.file_name().and_then(|s| s.to_str()).unwrap_or("");
        if path.is_dir() {
            if matches!(name, ".git" | "target" | ".venv" | "node_modules") {
                continue;
            }
            collect_source_files(&path, out)?;
        } else if matches!(
            path.extension().and_then(|e| e.to_str()),
            Some("rs" | "py" | "ts" | "js" | "go" | "dart")
        ) {
            out.push(path);
        }
    }
    Ok(())
}
