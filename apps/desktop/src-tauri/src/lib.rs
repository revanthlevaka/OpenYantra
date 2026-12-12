mod ui_server;

use oyantra_core::{
    analyze_drift, compile_context, detect_default_provider, export_to_ods, hybrid_search,
    list_plugins, load_canvas, run_nidra_dream, save_canvas, CanvasBoard, CompiledContext,
    DreamReport, DriftReport, GraphSnapshot, HealthSummary, MarkdownNote, MemoryRecord, OyantraDb,
    PluginManifest, ProviderStatus, SearchResult, VaultEngine,
};
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;
use tauri::{Manager, State};

struct AppState {
    db: Mutex<OyantraDb>,
    vault: Mutex<VaultEngine>,
    data_dir: PathBuf,
}

#[tauri::command]
fn search_memories(state: State<AppState>, query: String, limit: Option<usize>) -> Result<Vec<SearchResult>, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    hybrid_search(&db, &query, limit.unwrap_or(20)).map_err(|e| e.to_string())
}

#[tauri::command]
fn write_memory(
    state: State<AppState>,
    sheet: String,
    topic: String,
    content: String,
    importance: Option<u8>,
) -> Result<MemoryRecord, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.write_memory(&sheet, &topic, &content, "Desktop-User", importance.unwrap_or(6), true)
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn tombstone_topic(state: State<AppState>, sheet: String, topic: String) -> Result<usize, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.tombstone_topic(&sheet, &topic, "Desktop-User").map_err(|e| e.to_string())
}

#[tauri::command]
fn sync_vault(state: State<AppState>) -> Result<usize, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    vault.sync_to_db(&db).map_err(|e| e.to_string())
}

#[tauri::command]
fn get_backlinks(state: State<AppState>, topic: String) -> Result<Vec<MemoryRecord>, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.get_backlinks(&topic).map_err(|e| e.to_string())
}

#[tauri::command]
fn get_graph(state: State<AppState>) -> Result<GraphSnapshot, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.get_graph().map_err(|e| e.to_string())
}

#[tauri::command]
fn generate_daily_note(state: State<AppState>) -> Result<MarkdownNote, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    vault.generate_daily_note(&db).map_err(|e| e.to_string())
}

#[tauri::command]
fn get_health(state: State<AppState>) -> Result<HealthSummary, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.health_summary().map_err(|e| e.to_string())
}

#[tauri::command]
fn list_notes(state: State<AppState>) -> Result<Vec<MemoryRecord>, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.list_all_active().map_err(|e| e.to_string())
}

#[tauri::command]
fn save_note(
    state: State<AppState>,
    folder: String,
    topic: String,
    body: String,
    importance: Option<u8>,
) -> Result<MarkdownNote, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    let note = vault
        .write_note(
            &folder,
            &topic,
            &folder,
            &topic,
            &body,
            "Desktop-User",
            importance.unwrap_or(7),
            vec![],
        )
        .map_err(|e| e.to_string())?;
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
    )
    .map_err(|e| e.to_string())?;
    Ok(note)
}

#[tauri::command]
fn export_ods(state: State<AppState>) -> Result<String, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    let out_path = state.data_dir.join("chitrapat.ods");
    let count = export_to_ods(&db, &out_path).map_err(|e| e.to_string())?;
    Ok(format!("Exported {count} record(s) to {}", out_path.display()))
}

#[tauri::command]
fn get_ai_provider() -> ProviderStatus {
    detect_default_provider()
}

#[tauri::command]
fn run_dream(state: State<AppState>) -> Result<DreamReport, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    run_nidra_dream(&db).map_err(|e| e.to_string())
}

#[tauri::command]
fn compile_sutra_context(
    state: State<AppState>,
    query: String,
    budget: Option<usize>,
) -> Result<CompiledContext, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    compile_context(&db, &query, budget.unwrap_or(512)).map_err(|e| e.to_string())
}

#[tauri::command]
fn check_drift(state: State<AppState>) -> Result<DriftReport, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    analyze_drift(&db).map_err(|e| e.to_string())
}

#[tauri::command]
fn save_canvas_board(state: State<AppState>, board: CanvasBoard) -> Result<(), String> {
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    save_canvas(vault.root(), &board).map_err(|e| e.to_string())
}

#[tauri::command]
fn load_canvas_board(state: State<AppState>, name: String) -> Result<CanvasBoard, String> {
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    load_canvas(vault.root(), &name).map_err(|e| e.to_string())
}

#[tauri::command]
fn get_plugins(state: State<AppState>) -> Result<Vec<PluginManifest>, String> {
    let vault = state.vault.lock().map_err(|e| e.to_string())?;
    list_plugins(vault.root()).map_err(|e| e.to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let mut data_dir = app.path().app_data_dir().unwrap_or_else(|_| PathBuf::from("."));
            if let Ok(env_db) = std::env::var("OYANTRA_DB") {
                let p = PathBuf::from(env_db);
                if let Some(parent) = p.parent() {
                    if !parent.as_os_str().is_empty() {
                        data_dir = parent.to_path_buf();
                    }
                }
            } else if let Some(home) = std::env::var_os("HOME").map(PathBuf::from) {
                let candidates = [
                    home.join("openyantra/oyantra.db"),
                    home.join("oyantra/oyantra.db"),
                ];
                for c in candidates {
                    if c.exists() {
                        if let Some(parent) = c.parent() {
                            data_dir = parent.to_path_buf();
                            break;
                        }
                    }
                }
            }
            fs::create_dir_all(&data_dir)?;
            let db_path = data_dir.join("oyantra.db");
            let vault_path = data_dir.join("Vault");
            let db = OyantraDb::open(&db_path)
                .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
            let vault = VaultEngine::new(&vault_path)
                .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
            app.manage(AppState {
                db: Mutex::new(db),
                vault: Mutex::new(vault),
                data_dir,
            });
            if let Ok(port) = ui_server::start_embedded_ui_server(db_path, vault_path) {
                if let Some(win) = app.get_webview_window("main") {
                    if let Ok(parsed) = url::Url::parse(&format!("http://127.0.0.1:{port}/")) {
                        let _ = win.navigate(parsed);
                    }
                }
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            search_memories,
            write_memory,
            tombstone_topic,
            sync_vault,
            get_backlinks,
            get_graph,
            generate_daily_note,
            get_health,
            list_notes,
            save_note,
            export_ods,
            get_ai_provider,
            run_dream,
            compile_sutra_context,
            check_drift,
            save_canvas_board,
            load_canvas_board,
            get_plugins
        ])
        .run(tauri::generate_context!())
        .expect("error while running OpenYantra Desktop");
}
