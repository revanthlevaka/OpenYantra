use crate::Result;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PluginManifest {
    pub id: String,
    pub name: String,
    pub version: String,
    pub kind: String,
    #[serde(default)]
    pub permissions: Vec<String>,
    pub custom_css: Option<String>,
}

/// Discover sandboxed theme and command plugins in `vault_root/.oyantra/plugins/`.
pub fn list_plugins(vault_root: impl AsRef<Path>) -> Result<Vec<PluginManifest>> {
    let dir = vault_root.as_ref().join(".oyantra").join("plugins");
    if !dir.exists() {
        return Ok(Vec::new());
    }
    let mut out = Vec::new();
    for entry in fs::read_dir(dir)? {
        let path = entry?.path();
        if path.extension().and_then(|e| e.to_str()) == Some("json") {
            if let Ok(raw) = fs::read_to_string(&path) {
                if let Ok(manifest) = serde_json::from_str::<PluginManifest>(&raw) {
                    out.push(manifest);
                }
            }
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn loads_sandboxed_plugin_manifests() {
        let dir = std::env::temp_dir().join(format!("oyantra_plug_test_{}", uuid::Uuid::new_v4()));
        let pdir = dir.join(".oyantra").join("plugins");
        fs::create_dir_all(&pdir).unwrap();
        fs::write(
            pdir.join("mandala-solar.json"),
            r#"{"id":"mandala-solar","name":"Mandala Solar","version":"1.0.0","kind":"theme","permissions":["css"]}"#,
        )
        .unwrap();
        let list = list_plugins(&dir).unwrap();
        assert_eq!(list.len(), 1);
        assert_eq!(list[0].id, "mandala-solar");
        let _ = fs::remove_dir_all(&dir);
    }
}
