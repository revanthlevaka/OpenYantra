use oyantra_core::{MemoryRecord, OyantraDb, SearchResult};
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;
use tauri::{Manager, State};

struct AppState {
    db: Mutex<OyantraDb>,
}

#[tauri::command]
fn search_memories(state: State<AppState>, query: String, limit: Option<usize>) -> Result<Vec<SearchResult>, String> {
    let db = state.db.lock().map_err(|e| e.to_string())?;
    db.search(&query, limit.unwrap_or(20)).map_err(|e| e.to_string())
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

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let data_dir = app.path().app_data_dir().unwrap_or_else(|_| PathBuf::from("."));
            fs::create_dir_all(&data_dir)?;
            let db = OyantraDb::open(data_dir.join("oyantra.db"))
                .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
            app.manage(AppState { db: Mutex::new(db) });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![search_memories, write_memory, tombstone_topic])
        .run(tauri::generate_context!())
        .expect("error while running Oyantra Desktop");
}
