use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

const BUNDLED_SKILL_MD: &str = include_str!("../../../skills/oyantra/SKILL.md");

#[derive(Debug, Clone)]
pub struct SetupResult {
    pub client: String,
    pub status: &'static str,
    pub config_path: PathBuf,
}

/// Detect default MCP configuration file paths across macOS, Windows, and Linux.
pub fn detect_client_configs() -> BTreeMap<&'static str, PathBuf> {
    let home = dirs_home();
    let mut configs = BTreeMap::new();

    #[cfg(target_os = "macos")]
    {
        configs.insert(
            "claude",
            home.join("Library/Application Support/Claude/claude_desktop_config.json"),
        );
    }
    #[cfg(target_os = "windows")]
    {
        let appdata = std::env::var_os("APPDATA")
            .map(PathBuf::from)
            .unwrap_or_else(|| home.join("AppData/Roaming"));
        configs.insert("claude", appdata.join("Claude/claude_desktop_config.json"));
    }
    #[cfg(all(not(target_os = "macos"), not(target_os = "windows")))]
    {
        configs.insert(
            "claude",
            home.join(".config/Claude/claude_desktop_config.json"),
        );
    }

    configs.insert("cursor", home.join(".cursor/mcp.json"));
    configs.insert("windsurf", home.join(".codeium/windsurf/mcp_config.json"));
    configs.insert("claude_code", home.join(".claude.json"));
    configs.insert("opencode", home.join(".config/opencode/mcp.json"));
    configs
}

fn dirs_home() -> PathBuf {
    std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

/// Safely inject the native Rust `yantra` MCP server into an MCP config JSON file.
pub fn setup_mcp_config(
    config_path: &Path,
    binary_path: &Path,
    db_path: &Path,
    vault_path: &Path,
) -> Result<&'static str, Box<dyn std::error::Error>> {
    let mut data: Value = json!({ "mcpServers": {} });
    let mut status = "created";

    if config_path.exists() {
        status = "updated";
        let bak = config_path.with_extension("json.bak");
        let _ = fs::copy(config_path, bak);
        if let Ok(raw) = fs::read_to_string(config_path) {
            if let Ok(parsed) = serde_json::from_str::<Value>(raw.trim()) {
                if parsed.is_object() {
                    data = parsed;
                }
            }
        }
    }

    if !data.get("mcpServers").map_or(false, Value::is_object) {
        data["mcpServers"] = json!({});
    }

    data["mcpServers"]["oyantra"] = json!({
        "command": binary_path.to_string_lossy(),
        "args": [
            "--db", db_path.to_string_lossy(),
            "--vault", vault_path.to_string_lossy(),
            "mcp"
        ]
    });

    if let Some(parent) = config_path.parent() {
        fs::create_dir_all(parent)?;
    }
    fs::write(config_path, serde_json::to_string_pretty(&data)?)?;
    Ok(status)
}

/// Auto-configure supported MCP clients (`all`, `claude`, `cursor`, `windsurf`, `claude_code`, `opencode`).
pub fn auto_setup_clients(
    client_filter: &str,
    db_path: &Path,
    vault_path: &Path,
) -> Result<Vec<SetupResult>, Box<dyn std::error::Error>> {
    let detected = detect_client_configs();
    let binary = std::env::current_exe().unwrap_or_else(|_| PathBuf::from("yantra"));
    let mut results = Vec::new();

    for (name, cfg) in detected {
        let should_run = if client_filter == "all" {
            name == "claude" || name == "cursor" || cfg.parent().map_or(false, Path::exists)
        } else {
            name == client_filter
        };

        if should_run {
            let status = setup_mcp_config(&cfg, &binary, db_path, vault_path)?;
            results.push(SetupResult {
                client: name.to_string(),
                status,
                config_path: cfg,
            });
        }
    }
    Ok(results)
}

/// Install the bundled Oyantra Agent Skill (`SKILL.md`) into `~/.claude/skills/oyantra` or `target_dir`.
pub fn install_agent_skill(target_dir: Option<&Path>) -> Result<PathBuf, Box<dyn std::error::Error>> {
    let dest_dir = match target_dir {
        Some(dir) => dir.to_path_buf(),
        None => dirs_home().join(".claude/skills/oyantra"),
    };
    fs::create_dir_all(&dest_dir)?;
    let dest_file = dest_dir.join("SKILL.md");
    fs::write(&dest_file, BUNDLED_SKILL_MD)?;
    Ok(dest_file)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_all_clients_and_installs_skill() {
        let clients = detect_client_configs();
        for key in ["claude", "cursor", "windsurf", "claude_code", "opencode"] {
            assert!(clients.contains_key(key));
        }

        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        let dir = std::env::temp_dir().join(format!("oyantra_skill_test_{}_{}", std::process::id(), nanos));
        let cfg = dir.join("mcp.json");
        fs::create_dir_all(&dir).unwrap();
        fs::write(&cfg, r#"{"mcpServers":{"other":{"command":"echo"}}}"#).unwrap();

        let status = setup_mcp_config(
            &cfg,
            Path::new("/usr/local/bin/yantra"),
            Path::new("/tmp/oyantra.db"),
            Path::new("/tmp/Vault"),
        )
        .unwrap();
        assert_eq!(status, "updated");
        assert!(cfg.with_extension("json.bak").exists());

        let parsed: Value = serde_json::from_str(&fs::read_to_string(&cfg).unwrap()).unwrap();
        assert!(parsed["mcpServers"]["other"].is_object());
        assert!(parsed["mcpServers"]["oyantra"].is_object());

        let skill_path = install_agent_skill(Some(&dir.join("skill"))).unwrap();
        assert!(fs::read_to_string(skill_path).unwrap().contains("name: oyantra"));

        let _ = fs::remove_dir_all(&dir);
    }
}
