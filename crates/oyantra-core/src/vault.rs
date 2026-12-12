use crate::db::OyantraDb;
use crate::mudra::compute_mudra;
use crate::Result;
use chrono::Utc;
use regex::Regex;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NoteFrontmatter {
    pub id: String,
    pub sheet: String,
    pub topic: String,
    pub confidence: f32,
    pub importance: u8,
    pub status: String,
    pub author: String,
    pub mudra: String,
    #[serde(default)]
    pub tags: Vec<String>,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MarkdownNote {
    pub path: PathBuf,
    pub frontmatter: NoteFrontmatter,
    pub body: String,
    pub wikilinks: Vec<String>,
    pub inline_tags: Vec<String>,
}

fn wikilink_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]").unwrap())
}

fn tag_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?:^|\s)#([A-Za-z][A-Za-z0-9_\-/]*)").unwrap())
}

/// Obsidian-compatible Markdown Vault manager with YAML frontmatter and Mudra sealing.
pub struct VaultEngine {
    root: PathBuf,
}

impl VaultEngine {
    pub fn new(root: impl Into<PathBuf>) -> Result<Self> {
        let root = root.into();
        fs::create_dir_all(&root)?;
        for folder in ["Inbox", "Daily", "Projects", "Beliefs", "People", "Tasks", "Loops"] {
            fs::create_dir_all(root.join(folder))?;
        }
        Ok(Self { root })
    }

    pub fn root(&self) -> &Path {
        &self.root
    }

    /// Extract `[[wikilinks]]` and `#tags` from Markdown body text.
    pub fn extract_links_and_tags(body: &str) -> (Vec<String>, Vec<String>) {
        let mut links = Vec::new();
        for cap in wikilink_re().captures_iter(body) {
            if let Some(m) = cap.get(1) {
                let link = m.as_str().trim().to_string();
                if !links.contains(&link) {
                    links.push(link);
                }
            }
        }
        let mut tags = Vec::new();
        for cap in tag_re().captures_iter(body) {
            if let Some(m) = cap.get(1) {
                let t = m.as_str().trim().to_string();
                if !tags.contains(&t) {
                    tags.push(t);
                }
            }
        }
        (links, tags)
    }

    /// Write a Markdown note with canonical YAML frontmatter and SHA-256 Mudra seal.
    pub fn write_note(
        &self,
        folder: &str,
        filename: &str,
        sheet: &str,
        topic: &str,
        body: &str,
        author: &str,
        importance: u8,
        tags: Vec<String>,
    ) -> Result<MarkdownNote> {
        let now = Utc::now().to_rfc3339();
        let mudra = compute_mudra(sheet, topic, body, author, &now);
        let fm = NoteFrontmatter {
            id: uuid::Uuid::new_v4().to_string(),
            sheet: sheet.to_string(),
            topic: topic.to_string(),
            confidence: 0.95,
            importance: importance.clamp(1, 10),
            status: "active".to_string(),
            author: author.to_string(),
            mudra,
            tags,
            updated_at: now,
        };

        let yaml = serde_yaml::to_string(&fm)?;
        let content = format!("---\n{}---\n\n{}\n", yaml, body.trim());
        let target_dir = self.root.join(folder);
        fs::create_dir_all(&target_dir)?;
        let safe_name = filename.replace(['/', '\\'], "-");
        let path = target_dir.join(format!("{safe_name}.md"));
        fs::write(&path, content)?;

        let (wikilinks, inline_tags) = Self::extract_links_and_tags(body);
        Ok(MarkdownNote {
            path,
            frontmatter: fm,
            body: body.to_string(),
            wikilinks,
            inline_tags,
        })
    }

    /// Parse a Markdown note with YAML frontmatter from disk.
    pub fn read_note(&self, path: impl AsRef<Path>) -> Result<MarkdownNote> {
        let raw = fs::read_to_string(path.as_ref())?;
        let trimmed = raw.trim_start();
        if let Some(rest) = trimmed.strip_prefix("---\n") {
            if let Some((yaml_str, body)) = rest.split_once("\n---\n") {
                let fm: NoteFrontmatter = serde_yaml::from_str(yaml_str)?;
                let body_str = body.trim().to_string();
                let (wikilinks, inline_tags) = Self::extract_links_and_tags(&body_str);
                return Ok(MarkdownNote {
                    path: path.as_ref().to_path_buf(),
                    frontmatter: fm,
                    body: body_str,
                    wikilinks,
                    inline_tags,
                });
            }
        }
        Err(crate::OyantraError::Io(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "Missing YAML frontmatter",
        )))
    }

    /// Recursively sync all `.md` files in the vault into `OyantraDb` (`memories` + `edges`).
    /// Plain Markdown files without YAML frontmatter are automatically indexed with synthesized metadata.
    pub fn sync_to_db(&self, db: &OyantraDb) -> Result<usize> {
        let mut files = Vec::new();
        collect_md_files(&self.root, &mut files)?;
        let mut synced = 0usize;

        for path in files {
            if let Ok(note) = self.read_note(&path) {
                db.upsert_note_record(
                    &note.frontmatter.id,
                    &note.frontmatter.sheet,
                    &note.frontmatter.topic,
                    &note.body,
                    &note.frontmatter.author,
                    note.frontmatter.importance,
                    note.frontmatter.confidence,
                    &note.frontmatter.status,
                    &note.frontmatter.mudra,
                    &note.frontmatter.updated_at,
                    &note.wikilinks,
                )?;
                synced += 1;
            } else if let Ok(raw) = fs::read_to_string(&path) {
                let topic = path
                    .file_stem()
                    .and_then(|s| s.to_str())
                    .unwrap_or("Untitled")
                    .to_string();
                let sheet = path
                    .parent()
                    .and_then(|p| p.file_name())
                    .and_then(|s| s.to_str())
                    .unwrap_or("Inbox")
                    .to_string();
                let now = Utc::now().to_rfc3339();
                let id = format!("md:{}", path.strip_prefix(&self.root).unwrap_or(&path).display());
                let mudra = compute_mudra(&sheet, &topic, &raw, "Vault-Sync", &now);
                let (wikilinks, _) = Self::extract_links_and_tags(&raw);
                db.upsert_note_record(
                    &id,
                    &sheet,
                    &topic,
                    raw.trim(),
                    "Vault-Sync",
                    5,
                    0.9,
                    "active",
                    &mudra,
                    &now,
                    &wikilinks,
                )?;
                synced += 1;
            }
        }
        Ok(synced)
    }

    /// Generate today's Daily Note (`Daily/YYYY-MM-DD.md`) pre-populated with Open Loops and Tasks.
    pub fn generate_daily_note(&self, db: &OyantraDb) -> Result<MarkdownNote> {
        let today = Utc::now().format("%Y-%m-%d").to_string();
        let loops = db.list_sheet("Open Loops", 10)?;
        let tasks = db.list_sheet("Tasks", 10)?;

        let mut body = format!("# Daily Note -- {today}\n\n## Urgent Open Loops\n");
        if loops.is_empty() {
            body.push_str("- All clear -- no unresolved loops.\n");
        } else {
            for l in &loops {
                body.push_str(&format!("- [ ] **[[{}]]**: {}\n", l.topic, l.content));
            }
        }
        body.push_str("\n## Active Tasks\n");
        if tasks.is_empty() {
            body.push_str("- No pending tasks.\n");
        } else {
            for t in &tasks {
                body.push_str(&format!("- [ ] **[[{}]]**: {}\n", t.topic, t.content));
            }
        }

        self.write_note(
            "Daily",
            &today,
            "Session Log",
            &format!("Daily Note {today}"),
            &body,
            "Nidra-Morning",
            7,
            vec!["daily-note".to_string()],
        )
    }

    /// Export Obsidian Bases (`Oyantra.base`) and JSON Canvas 1.0 (`Knowledge Map.canvas`).
    pub fn export_bases_and_canvas(&self, db: &OyantraDb) -> Result<Vec<PathBuf>> {
        let mut exported = Vec::new();

        let base_content = [
            "filters:",
            "  or:",
            "    - 'sheet == \"Projects\"'",
            "    - 'sheet == \"Beliefs\"'",
            "    - 'sheet == \"Loops\"'",
            "    - 'sheet == \"Inbox\"'",
            "views:",
            "  - type: table",
            "    name: Active Projects & Memory",
            "    order:",
            "      - file.name",
            "      - sheet",
            "      - status",
            "      - importance",
            "",
        ]
        .join("\n");
        let base_path = self.root.join("Oyantra.base");
        fs::write(&base_path, base_content)?;
        exported.push(base_path);

        let mut nodes = vec![
            serde_json::json!({"id":"oy-root","type":"text","text":"# Oyantra Cognitive Ledger","x":0,"y":0,"width":280,"height":90}),
            serde_json::json!({"id":"oy-beliefs","type":"text","text":"Beliefs & Principles","x":-320,"y":160,"width":240,"height":90}),
            serde_json::json!({"id":"oy-loops","type":"text","text":"Open Loops & Tasks","x":320,"y":160,"width":240,"height":90}),
        ];
        let mut edges = vec![
            serde_json::json!({"id":"e-root-beliefs","fromNode":"oy-root","toNode":"oy-beliefs"}),
            serde_json::json!({"id":"e-root-loops","fromNode":"oy-root","toNode":"oy-loops"}),
        ];

        let projects = db.list_sheet("Projects", 12)?;
        for (idx, proj) in projects.iter().enumerate() {
            let nid = format!("oy-proj-{idx}");
            let safe = proj.topic.replace(['/', ':', '*', '?', '"', '<', '>', '|'], "_");
            let x = ((idx as i32 % 3) - 1) * 290;
            let y = 320 + (idx as i32 / 3) * 140;
            nodes.push(serde_json::json!({
                "id": nid,
                "type": "file",
                "file": format!("Projects/{safe}.md"),
                "x": x,
                "y": y,
                "width": 250,
                "height": 100
            }));
            edges.push(serde_json::json!({"id": format!("e-root-{nid}"), "fromNode": "oy-root", "toNode": nid}));
        }

        let canvas_path = self.root.join("Knowledge Map.canvas");
        let canvas_json = serde_json::to_string_pretty(&serde_json::json!({
            "nodes": nodes,
            "edges": edges
        }))?;
        fs::write(&canvas_path, canvas_json)?;
        exported.push(canvas_path);

        Ok(exported)
    }

    /// Watch the Markdown vault for edits (e.g. from Obsidian connectors) and sync into SQLite WAL.
    pub fn watch_vault(
        &self,
        db: &OyantraDb,
        interval_secs: f64,
        max_cycles: Option<usize>,
    ) -> Result<usize> {
        let mut snapshot = snapshot_md_mtimes(&self.root)?;
        let mut sync_cycles = 0usize;
        let mut cycles = 0usize;
        let delay = std::time::Duration::from_secs_f64(interval_secs.max(0.01));

        while max_cycles.map_or(true, |m| cycles < m) {
            std::thread::sleep(delay);
            cycles += 1;
            let current = snapshot_md_mtimes(&self.root)?;
            if current != snapshot {
                self.sync_to_db(db)?;
                snapshot = current;
                sync_cycles += 1;
            }
        }
        Ok(sync_cycles)
    }
}

fn snapshot_md_mtimes(root: &Path) -> Result<Vec<(PathBuf, std::time::SystemTime)>> {
    let mut files = Vec::new();
    collect_md_files(root, &mut files)?;
    files.sort();
    let mut out = Vec::with_capacity(files.len());
    for f in files {
        if let Ok(meta) = fs::metadata(&f) {
            if let Ok(mtime) = meta.modified() {
                out.push((f, mtime));
            }
        }
    }
    Ok(out)
}

fn collect_md_files(dir: &Path, out: &mut Vec<PathBuf>) -> Result<()> {
    if !dir.exists() {
        return Ok(());
    }
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let path = entry.path();
        if path.is_dir() {
            collect_md_files(&path, out)?;
        } else if path.extension().and_then(|e| e.to_str()) == Some("md") {
            out.push(path);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_wikilinks_and_tags() {
        let (links, tags) = VaultEngine::extract_links_and_tags(
            "Connected to [[SQLite WAL]] and [[Sutradhar#Graph|Graph]]. #architecture #local-first",
        );
        assert_eq!(links, vec!["SQLite WAL", "Sutradhar"]);
        assert_eq!(tags, vec!["architecture", "local-first"]);
    }

    #[test]
    fn syncs_vault_notes_and_backlinks() {
        let dir = std::env::temp_dir().join(format!("oyantra_vault_test_{}", uuid::Uuid::new_v4()));
        let vault = VaultEngine::new(&dir).unwrap();
        let db = OyantraDb::open(dir.join("oyantra.db")).unwrap();

        vault
            .write_note(
                "Projects",
                "TauriApp",
                "Projects",
                "TauriApp",
                "Uses [[SQLite WAL]] for <1ms reads. #desktop",
                "Architect",
                9,
                vec!["desktop".into()],
            )
            .unwrap();

        let synced = vault.sync_to_db(&db).unwrap();
        assert_eq!(synced, 1);

        let backlinks = db.get_backlinks("SQLite WAL").unwrap();
        assert_eq!(backlinks.len(), 1);
        assert_eq!(backlinks[0].topic, "TauriApp");

        let graph = db.get_graph().unwrap();
        assert_eq!(graph.nodes.len(), 1);
        assert_eq!(graph.edges.len(), 1);

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn exports_bases_and_canvas_and_watches_vault() {
        let dir = std::env::temp_dir().join(format!("oyantra_vault_watch_{}", uuid::Uuid::new_v4()));
        let vault = VaultEngine::new(&dir).unwrap();
        let db = OyantraDb::open(dir.join("oyantra.db")).unwrap();

        db.write_memory("Projects", "Oyantra", "Rust core", "User", 9, true)
            .unwrap();
        let exported = vault.export_bases_and_canvas(&db).unwrap();
        assert_eq!(exported.len(), 2);
        assert!(dir.join("Oyantra.base").exists());
        assert!(dir.join("Knowledge Map.canvas").exists());

        let cycles = vault.watch_vault(&db, 0.01, Some(1)).unwrap();
        assert_eq!(cycles, 0);

        let _ = fs::remove_dir_all(&dir);
    }
}
