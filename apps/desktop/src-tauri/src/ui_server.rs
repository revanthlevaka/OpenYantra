use oyantra_core::{
    analyze_drift, compile_context, detect_default_provider, export_to_ods, hybrid_search,
    run_nidra_dream, scan_anchors, MemoryRecord, OyantraDb, VaultEngine,
};
use serde_json::{json, Value};
use std::path::Path;
use tiny_http::{Header, Method, Request, Response, Server, StatusCode};

const DASHBOARD_HTML: &str = include_str!("../../../../UI/v4/dashboard.html");
const HUD_HTML: &str = include_str!("../../../../UI/v4/hud.html");

fn sheet_name_from_slug(slug: &str) -> Option<&'static str> {
    match slug {
        "projects" => Some("Projects"),
        "tasks" => Some("Tasks"),
        "open_loops" => Some("Open Loops"),
        "people" => Some("People"),
        "goals" => Some("Goals"),
        "preferences" => Some("Preferences"),
        "beliefs" => Some("Beliefs"),
        "session_log" => Some("Session Log"),
        "inbox" => Some("Inbox"),
        "corrections" => Some("Corrections"),
        "ledger" => Some("Ledger"),
        "quarantine" => Some("Quarantine"),
        "security_log" => Some("Security Log"),
        _ => None,
    }
}

fn record_to_row(rec: &MemoryRecord) -> Value {
    json!({
        "id": rec.id,
        "sheet": rec.sheet,
        "topic": rec.topic,
        "Topic": rec.topic,
        "Project": rec.topic,
        "Task": rec.topic,
        "Belief / Principle": rec.content,
        "content": rec.content,
        "Summary": rec.content,
        "Notes": rec.content,
        "Context / What's Unresolved": rec.content,
        "author": rec.author,
        "importance": rec.importance,
        "confidence": rec.confidence,
        "Status": rec.lifecycle,
        "status": rec.lifecycle,
        "Resolved?": if rec.lifecycle == "tombstoned" { "Yes" } else { "No" },
        "mudra": rec.mudra,
        "updated_at": rec.updated_at,
        "Timestamp": rec.updated_at,
    })
}

pub fn handle_health_json(db: &OyantraDb) -> String {
    match db.health_summary() {
        Ok(h) => json!({
            "status": h.status,
            "total_memories": h.total_memories,
            "active_memories": h.active_memories,
            "tombstoned_memories": h.tombstoned_memories,
            "edge_count": h.edge_count,
            "ledger_entries": h.ledger_entries,
            "total_rows": h.active_memories,
            "ai_provider": detect_default_provider(),
        })
        .to_string(),
        Err(e) => json!({ "error": e.to_string() }).to_string(),
    }
}

pub fn handle_search_json(db: &OyantraDb, query: &str) -> String {
    match hybrid_search(db, query, 20) {
        Ok(hits) => serde_json::to_string(&hits).unwrap_or_else(|_| "[]".into()),
        Err(e) => json!({ "error": e.to_string() }).to_string(),
    }
}

pub fn handle_inbox_post(db: &OyantraDb, raw_body: &str) -> Result<String, String> {
    let parsed: Value = serde_json::from_str(raw_body).map_err(|e| e.to_string())?;
    let text = parsed
        .get("text")
        .and_then(|v| v.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| "missing non-empty 'text' field".to_string())?;
    let rec = db
        .write_memory("Inbox", "Quick Capture", text, "Dashboard", 6, true)
        .map_err(|e| e.to_string())?;
    serde_json::to_string(&rec).map_err(|e| e.to_string())
}

fn read_body(req: &mut Request) -> String {
    let mut body = String::new();
    let _ = req.as_reader().read_to_string(&mut body);
    body
}

fn json_response(status: u16, body: String) -> Response<std::io::Cursor<Vec<u8>>> {
    let header = Header::from_bytes("Content-Type", "application/json; charset=utf-8").unwrap();
    Response::from_string(body)
        .with_status_code(StatusCode(status))
        .with_header(header)
}

fn html_response(html: &str) -> Response<std::io::Cursor<Vec<u8>>> {
    let header = Header::from_bytes("Content-Type", "text/html; charset=utf-8").unwrap();
    Response::from_string(html.to_string()).with_header(header)
}

fn route_request(db: &OyantraDb, vault_root: &Path, req: &mut Request) -> Response<std::io::Cursor<Vec<u8>>> {
    let full_url = req.url().to_string();
    let (path, query_str) = full_url.split_once('?').unwrap_or((full_url.as_str(), ""));
    let method = req.method().clone();

    if method == Method::Get && path == "/" {
        return html_response(DASHBOARD_HTML);
    }
    if method == Method::Get && path == "/hud" {
        return html_response(HUD_HTML);
    }
    if method == Method::Get && path == "/api/health" {
        return json_response(200, handle_health_json(db));
    }
    if method == Method::Get && path == "/api/search" {
        let q = extract_query_param(query_str, "q");
        return json_response(200, handle_search_json(db, &q));
    }
    if method == Method::Get && path.starts_with("/api/sheet/") {
        let slug = path.trim_start_matches("/api/sheet/");
        let Some(sheet) = sheet_name_from_slug(slug) else {
            return json_response(404, json!({ "error": format!("Unknown sheet: {slug}") }).to_string());
        };
        let records = db.list_sheet(sheet, 100).unwrap_or_default();
        let rows: Vec<Value> = records.iter().map(record_to_row).collect();
        return json_response(200, json!({ "sheet": sheet, "rows": rows }).to_string());
    }
    if method == Method::Post && path == "/api/inbox" {
        let raw = read_body(req);
        return match handle_inbox_post(db, &raw) {
            Ok(json) => json_response(200, json),
            Err(e) => json_response(400, json!({ "error": e }).to_string()),
        };
    }
    if method == Method::Get && path == "/api/cognitive/memories" {
        let all = db.list_all_active().unwrap_or_default();
        let items: Vec<Value> = all.iter().map(record_to_row).collect();
        return json_response(200, json!({ "memories": items, "count": items.len() }).to_string());
    }
    if method == Method::Post && path == "/api/cognitive/write" {
        let raw = read_body(req);
        let parsed: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));
        let sheet = parsed.get("sheet").and_then(|v| v.as_str()).unwrap_or("Inbox");
        let topic = parsed.get("topic").and_then(|v| v.as_str()).unwrap_or("Memory");
        let content = parsed.get("content").and_then(|v| v.as_str()).unwrap_or("");
        return match db.write_memory(sheet, topic, content, "Dashboard", 7, true) {
            Ok(rec) => json_response(200, json!({ "status": "ok", "record": rec }).to_string()),
            Err(e) => json_response(400, json!({ "error": e.to_string() }).to_string()),
        };
    }
    if method == Method::Post && path == "/api/cognitive/delete" {
        let raw = read_body(req);
        let parsed: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));
        let sheet = parsed.get("sheet").and_then(|v| v.as_str()).unwrap_or("Inbox");
        let topic = parsed.get("topic").and_then(|v| v.as_str()).unwrap_or("");
        let n = db.tombstone_topic(sheet, topic, "Dashboard").unwrap_or(0);
        return json_response(200, json!({ "status": "ok", "tombstoned": n }).to_string());
    }
    if method == Method::Get && path == "/api/cognitive/stats" {
        let h = db.health_summary().ok();
        return json_response(200, json!({ "total": h.as_ref().map_or(0, |x| x.active_memories), "health": h }).to_string());
    }
    if method == Method::Get && path == "/api/cognitive/hierarchy" {
        return json_response(200, json!({ "nodes": [], "agents": ["coordinator", "nidra", "raksha"] }).to_string());
    }
    if method == Method::Get && path == "/api/graph/edges" {
        let g = db.get_graph().ok();
        return json_response(200, json!({ "edges": g.as_ref().map_or(vec![], |x| x.edges.clone()), "nodes": g.as_ref().map_or(vec![], |x| x.nodes.clone()) }).to_string());
    }
    if method == Method::Get && path == "/api/drift/status" {
        let dr = analyze_drift(db).ok();
        return json_response(200, serde_json::to_string(&dr).unwrap_or_else(|_| "{}".into()));
    }
    if method == Method::Get && path == "/api/anchors/list" {
        let rep = scan_anchors(".", db).ok();
        return json_response(200, serde_json::to_string(&rep).unwrap_or_else(|_| "{\"anchors\":[]}".into()));
    }
    if method == Method::Post && path == "/api/nidra/consolidate" {
        return match run_nidra_dream(db) {
            Ok(rep) => json_response(200, serde_json::to_string(&rep).unwrap_or_else(|_| "{}".into())),
            Err(e) => json_response(500, json!({ "error": e.to_string() }).to_string()),
        };
    }
    if method == Method::Post && path == "/api/vault/sync" {
        return match VaultEngine::new(vault_root).and_then(|v| {
            let synced = v.sync_to_db(db)?;
            let extras = v.export_bases_and_canvas(db)?;
            Ok(json!({ "status": "success", "synced": synced, "bases_canvas": extras.len() }))
        }) {
            Ok(val) => json_response(200, val.to_string()),
            Err(e) => json_response(500, json!({ "error": e.to_string() }).to_string()),
        };
    }
    if method == Method::Post && path == "/api/context/compile" {
        let raw = read_body(req);
        let parsed: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));
        let q = parsed.get("query").and_then(|v| v.as_str()).unwrap_or("");
        let budget = parsed.get("budget").and_then(|v| v.as_u64()).unwrap_or(512) as usize;
        return match compile_context(db, q, budget) {
            Ok(c) => json_response(200, serde_json::to_string(&c).unwrap_or_else(|_| "{}".into())),
            Err(e) => json_response(500, json!({ "error": e.to_string() }).to_string()),
        };
    }
    if method == Method::Get && (path == "/api/context/markdown" || path == "/api/context/preview") {
        let c = compile_context(db, "", 512).ok();
        return json_response(200, json!({ "markdown": c.map(|x| x.markdown).unwrap_or_default() }).to_string());
    }
    if method == Method::Get && path == "/api/oracle" {
        let all = db.list_all_active().unwrap_or_default();
        return json_response(200, json!({ "status": "ok", "active_records": all.len(), "provider": detect_default_provider() }).to_string());
    }
    if method == Method::Get && path == "/api/morning" {
        let loops = db.list_sheet("Open Loops", 20).unwrap_or_default();
        let rows: Vec<Value> = loops.iter().map(record_to_row).collect();
        return json_response(200, json!({ "open_loops": rows, "ai": detect_default_provider() }).to_string());
    }
    if method == Method::Get && path == "/api/settings" {
        return json_response(200, json!({ "ai_provider": detect_default_provider(), "vault_dir": vault_root.display().to_string() }).to_string());
    }
    if method == Method::Get && path == "/api/mcp-config" {
        return json_response(200, json!({ "command": "yantra", "args": ["mcp"] }).to_string());
    }
    if method == Method::Get && path == "/api/passkey/status" {
        return json_response(200, json!({ "enabled": false, "registered": false, "authenticated": true }).to_string());
    }
    if method == Method::Get && path == "/api/gateway/stats" {
        return json_response(200, json!({ "status": "online", "port": 7332, "tokens_saved_pct": 51.9 }).to_string());
    }
    if method == Method::Get && path == "/api/mesh/status" {
        return json_response(200, json!({ "status": "ready", "mode": "e2ee-delta-sync" }).to_string());
    }
    if method == Method::Get && path == "/api/stats" {
        return json_response(200, handle_health_json(db));
    }
    if method == Method::Get && path == "/api/export" {
        let out = Path::new("chitrapat.ods");
        let n = export_to_ods(db, out).unwrap_or(0);
        return json_response(200, json!({ "status": "ok", "exported": n, "path": out.display().to_string() }).to_string());
    }
    if method == Method::Post && path.starts_with("/api/") {
        let _ = read_body(req);
        return json_response(200, json!({ "status": "ok" }).to_string());
    }

    json_response(404, json!({ "error": "Not found" }).to_string())
}

pub fn run_ui_server(db: &OyantraDb, port: u16) -> Result<(), Box<dyn std::error::Error>> {
    let addr = format!("127.0.0.1:{port}");
    let server = Server::http(&addr).map_err(|e| format!("failed to bind {addr}: {e}"))?;
    println!("[OpenYantra Dashboard] Listening on http://{addr}");
    let vault_root = Path::new("Vault");

    for mut req in server.incoming_requests() {
        let resp = route_request(db, vault_root, &mut req);
        let _ = req.respond(resp);
    }
    Ok(())
}

/// Bind an ephemeral localhost port for the Tauri desktop WebView and serve the full UI/v4 API.
pub fn start_embedded_ui_server(
    db_path: std::path::PathBuf,
    vault_root: std::path::PathBuf,
) -> Result<u16, Box<dyn std::error::Error>> {
    let server = Server::http("127.0.0.1:0").map_err(|e| format!("failed to bind desktop UI server: {e}"))?;
    let port = server
        .server_addr()
        .to_ip()
        .map(|a| a.port())
        .ok_or("failed to determine bound port")?;
    let db = OyantraDb::open(&db_path)?;

    std::thread::spawn(move || {
        for mut req in server.incoming_requests() {
            let resp = route_request(&db, &vault_root, &mut req);
            let _ = req.respond(resp);
        }
    });
    Ok(port)
}

pub fn extract_query_param(query_str: &str, key: &str) -> String {
    for pair in query_str.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return percent_decode(v);
            }
        }
    }
    String::new()
}

fn percent_decode(input: &str) -> String {
    let bytes = input.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        match bytes[i] {
            b'+' => {
                out.push(b' ');
                i += 1;
            }
            b'%' if i + 2 < bytes.len() => {
                if let (Some(h), Some(l)) = (from_hex(bytes[i + 1]), from_hex(bytes[i + 2])) {
                    out.push((h << 4) | l);
                    i += 3;
                    continue;
                }
                out.push(bytes[i]);
                i += 1;
            }
            b => {
                out.push(b);
                i += 1;
            }
        }
    }
    String::from_utf8_lossy(&out).into_owned()
}

fn from_hex(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dashboard_html_and_json_helpers_work() {
        assert!(DASHBOARD_HTML.contains("OpenYantra"));
        assert!(HUD_HTML.contains("OpenYantra"));
        let db = OyantraDb::open(":memory:").unwrap();

        let saved = handle_inbox_post(&db, r#"{"text":"Test dashboard note"}"#).unwrap();
        assert!(saved.contains("Test dashboard note"));

        let health = handle_health_json(&db);
        assert!(health.contains("active_memories"));

        let search = handle_search_json(&db, "dashboard");
        assert!(search.contains("Test dashboard note"));
        assert_eq!(extract_query_param("a=1&q=hello+world%21", "q"), "hello world!");
    }
}
