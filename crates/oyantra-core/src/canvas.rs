use crate::Result;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CanvasNode {
    pub id: String,
    pub label: String,
    pub note_topic: Option<String>,
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub color: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CanvasEdge {
    pub id: String,
    pub from_node: String,
    pub to_node: String,
    pub label: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CanvasBoard {
    pub name: String,
    pub nodes: Vec<CanvasNode>,
    pub edges: Vec<CanvasEdge>,
}

/// Save an infinite whiteboard `.canvas` JSON file under `vault_root/Canvas/`.
pub fn save_canvas(vault_root: impl AsRef<Path>, board: &CanvasBoard) -> Result<()> {
    let dir = vault_root.as_ref().join("Canvas");
    fs::create_dir_all(&dir)?;
    let safe = board.name.replace(['/', '\\'], "-");
    let path = dir.join(format!("{safe}.canvas"));
    let json = serde_json::to_string_pretty(board)?;
    fs::write(path, json)?;
    Ok(())
}

/// Load a `.canvas` whiteboard from `vault_root/Canvas/`.
pub fn load_canvas(vault_root: impl AsRef<Path>, name: &str) -> Result<CanvasBoard> {
    let safe = name.replace(['/', '\\'], "-");
    let path = vault_root.as_ref().join("Canvas").join(format!("{safe}.canvas"));
    let raw = fs::read_to_string(path)?;
    Ok(serde_json::from_str(&raw)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn canvas_roundtrip() {
        let dir = std::env::temp_dir().join(format!("oyantra_canvas_test_{}", uuid::Uuid::new_v4()));
        let board = CanvasBoard {
            name: "Architecture".into(),
            nodes: vec![CanvasNode {
                id: "n1".into(),
                label: "SQLite WAL".into(),
                note_topic: Some("SQLite WAL".into()),
                x: 120.0,
                y: 80.0,
                width: 220.0,
                height: 100.0,
                color: Some("#1c6fff".into()),
            }],
            edges: vec![],
        };
        save_canvas(&dir, &board).unwrap();
        let loaded = load_canvas(&dir, "Architecture").unwrap();
        assert_eq!(loaded.nodes.len(), 1);
        assert_eq!(loaded.nodes[0].label, "SQLite WAL");
        let _ = fs::remove_dir_all(&dir);
    }
}
