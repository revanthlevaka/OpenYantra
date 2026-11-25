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
}
