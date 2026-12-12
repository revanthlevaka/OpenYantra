use crate::db::OyantraDb;
use crate::Result;
use serde::{Deserialize, Serialize};
use std::path::Path;
use std::process::Command;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum AiProvider {
    AppleFm,
    Ollama,
    Heuristic,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProviderStatus {
    pub provider: AiProvider,
    pub label: String,
    pub available: bool,
    pub offline: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DreamReport {
    pub provider: AiProvider,
    pub open_loops_reviewed: usize,
    pub summary: String,
}

/// Detect the default local AI provider.
/// On macOS and iOS, defaults to Apple Foundation Model on Apple Neural Engine when available.
pub fn detect_default_provider() -> ProviderStatus {
    #[cfg(any(target_os = "macos", target_os = "ios"))]
    {
        if let Ok(explicit) = std::env::var("OYANTRA_NIDRA_PROVIDER") {
            match explicit.to_lowercase().as_str() {
                "ollama" => {
                    return ProviderStatus {
                        provider: AiProvider::Ollama,
                        label: "Local Ollama".into(),
                        available: true,
                        offline: true,
                    };
                }
                "heuristic" => {
                    return ProviderStatus {
                        provider: AiProvider::Heuristic,
                        label: "Deterministic Heuristic".into(),
                        available: true,
                        offline: true,
                    };
                }
                _ => {}
            }
        }

        #[cfg(target_os = "macos")]
        if Path::new("/usr/bin/fm").exists() {
            return ProviderStatus {
                provider: AiProvider::AppleFm,
                label: "Apple Foundation Model (ANE)".into(),
                available: true,
                offline: true,
            };
        }

        #[cfg(target_os = "ios")]
        return ProviderStatus {
            provider: AiProvider::AppleFm,
            label: "Apple Foundation Model (iOS ANE)".into(),
            available: true,
            offline: true,
        };
    }

    ProviderStatus {
        provider: AiProvider::Heuristic,
        label: "Deterministic Heuristic".into(),
        available: true,
        offline: true,
    }
}

/// Run Nidra memory consolidation using Apple Foundation Model (`/usr/bin/fm`) on macOS or local fallback.
pub fn run_nidra_dream(db: &OyantraDb) -> Result<DreamReport> {
    let status = detect_default_provider();
    let loops = db.list_sheet("Open Loops", 20)?;
    let tasks = db.list_sheet("Tasks", 20)?;

    let context_prompt = format!(
        "Summarize {} open loops and {} tasks into one concise architectural takeaway.",
        loops.len(),
        tasks.len()
    );

    let summary = match status.provider {
        AiProvider::AppleFm => run_apple_fm(&context_prompt).unwrap_or_else(|| {
            format!(
                "Consolidated {} open loop(s) and {} task(s) offline.",
                loops.len(),
                tasks.len()
            )
        }),
        AiProvider::Ollama | AiProvider::Heuristic => format!(
            "Consolidated {} open loop(s) and {} task(s) via {}.",
            loops.len(),
            tasks.len(),
            status.label
        ),
    };

    Ok(DreamReport {
        provider: status.provider,
        open_loops_reviewed: loops.len(),
        summary,
    })
}

fn run_apple_fm(prompt: &str) -> Option<String> {
    let output = Command::new("/usr/bin/fm")
        .args(["respond", prompt])
        .output()
        .ok()?;
    if output.status.success() {
        let text = String::from_utf8_lossy(&output.stdout).trim().to_string();
        if !text.is_empty() {
            return Some(text);
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn provider_detection_is_offline_and_valid() {
        let st = detect_default_provider();
        assert!(st.offline);
        assert!(st.available);
        if cfg!(target_os = "macos") && Path::new("/usr/bin/fm").exists() {
            assert_eq!(st.provider, AiProvider::AppleFm);
        }
    }
}
