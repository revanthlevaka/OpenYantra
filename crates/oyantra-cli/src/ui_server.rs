use oyantra_core::{hybrid_search, HealthSummary, MemoryRecord, OyantraDb};
use serde_json::{json, Value};
use std::io::Read;
use tiny_http::{Header, Method, Response, Server, StatusCode};

fn html_escape(input: &str) -> String {
    let mut out = String::with_capacity(input.len());
    for ch in input.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&#39;"),
            _ => out.push(ch),
        }
    }
    out
}

fn percent_decode(input: &str) -> String {
    let mut bytes = Vec::with_capacity(input.len());
    let raw = input.as_bytes();
    let mut i = 0;
    while i < raw.len() {
        if raw[i] == b'+' {
            bytes.push(b' ');
            i += 1;
        } else if raw[i] == b'%' && i + 2 < raw.len() {
            if let Ok(hex) = std::str::from_utf8(&raw[i + 1..i + 3]) {
                if let Ok(val) = u8::from_str_radix(hex, 16) {
                    bytes.push(val);
                    i += 3;
                    continue;
                }
            }
            bytes.push(raw[i]);
            i += 1;
        } else {
            bytes.push(raw[i]);
            i += 1;
        }
    }
    String::from_utf8_lossy(&bytes).into_owned()
}

/// Extract a query parameter value from a request URL such as `/api/search?q=rust+wal`.
pub fn extract_query_param(url: &str, key: &str) -> String {
    let Some((_, query)) = url.split_once('?') else {
        return String::new();
    };
    for pair in query.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return percent_decode(v);
            }
        }
    }
    String::new()
}

fn render_records_list(records: &[MemoryRecord], empty_msg: &str) -> String {
    if records.is_empty() {
        return format!(r#"<p class="empty">{}</p>"#, html_escape(empty_msg));
    }
    let mut items = String::from(r#"<ul class="record-list">"#);
    for rec in records {
        items.push_str(&format!(
            r#"<li class="record-item"><div class="record-meta"><span class="topic">{}</span><span class="badge">imp {}</span></div><p class="content">{}</p></li>"#,
            html_escape(&rec.topic),
            rec.importance,
            html_escape(&rec.content)
        ));
    }
    items.push_str("</ul>");
    items
}

/// Render the dark/amber Oyantra Dashboard HTML showing Health, Beliefs, Open Loops, and Quick Capture.
pub fn render_dashboard_html(
    health: &HealthSummary,
    beliefs: &[MemoryRecord],
    open_loops: &[MemoryRecord],
) -> String {
    let beliefs_html = render_records_list(beliefs, "No active beliefs recorded yet.");
    let loops_html = render_records_list(open_loops, "No open loops pending.");

    format!(
        r#"<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Oyantra Dashboard</title>
<style>
  :root {{
    --bg: #0b0d12;
    --panel: #131722;
    --border: #262c3d;
    --amber: #f59e0b;
    --amber-soft: rgba(245, 158, 11, 0.14);
    --text: #e5e7eb;
    --muted: #9ca3af;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
    padding: 24px;
  }}
  .container {{ max-width: 1120px; margin: 0 auto; }}
  header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
    padding-bottom: 16px;
    margin-bottom: 24px;
  }}
  h1 {{ margin: 0; font-size: 1.5rem; color: var(--amber); letter-spacing: 0.02em; }}
  .status-pill {{
    background: var(--amber-soft);
    color: var(--amber);
    border: 1px solid var(--amber);
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.8rem;
    text-transform: uppercase;
    font-weight: 600;
  }}
  .stats {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 12px;
    margin-bottom: 24px;
  }}
  .stat-card, .panel {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
  }}
  .stat-label {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; }}
  .stat-value {{ font-size: 1.6rem; font-weight: 700; color: var(--amber); margin-top: 4px; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 20px;
    margin-bottom: 24px;
  }}
  h2 {{ margin: 0 0 12px 0; font-size: 1.05rem; color: var(--amber); }}
  .record-list {{ list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }}
  .record-item {{
    background: rgba(255, 255, 255, 0.02);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
  }}
  .record-meta {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
  .topic {{ font-weight: 600; color: #f9fafb; }}
  .badge {{
    font-size: 0.72rem;
    color: var(--amber);
    background: var(--amber-soft);
    padding: 2px 8px;
    border-radius: 999px;
  }}
  .content {{ margin: 0; font-size: 0.9rem; color: var(--muted); }}
  .empty {{ color: var(--muted); font-size: 0.9rem; margin: 0; }}
  form {{ display: flex; gap: 10px; flex-wrap: wrap; }}
  input[type="text"], textarea {{
    flex: 1;
    min-width: 220px;
    background: #0b0d12;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 0.95rem;
  }}
  button {{
    background: var(--amber);
    color: #0b0d12;
    border: none;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: 700;
    cursor: pointer;
  }}
  button:hover {{ filter: brightness(1.08); }}
  #capture-status, #search-results {{ margin-top: 12px; font-size: 0.9rem; color: var(--muted); }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>Oyantra Memory Dashboard</h1>
    <span class="status-pill">{status}</span>
  </header>

  <section class="stats" aria-label="Health Summary">
    <div class="stat-card"><div class="stat-label">Total Memories</div><div class="stat-value">{total}</div></div>
    <div class="stat-card"><div class="stat-label">Active</div><div class="stat-value">{active}</div></div>
    <div class="stat-card"><div class="stat-label">Tombstoned</div><div class="stat-value">{tombstoned}</div></div>
    <div class="stat-card"><div class="stat-label">Graph Edges</div><div class="stat-value">{edges}</div></div>
    <div class="stat-card"><div class="stat-label">Ledger Entries</div><div class="stat-value">{ledger}</div></div>
  </section>

  <section class="grid">
    <div class="panel">
      <h2>Quick Capture (Inbox)</h2>
      <form id="capture-form">
        <input id="capture-text" type="text" placeholder="Capture a thought, decision, or reminder..." required />
        <button type="submit">Save to Inbox</button>
      </form>
      <div id="capture-status"></div>
    </div>
    <div class="panel">
      <h2>Hybrid Search</h2>
      <form id="search-form">
        <input id="search-query" type="text" placeholder="Search memories..." />
        <button type="submit">Search</button>
      </form>
      <div id="search-results"></div>
    </div>
  </section>

  <section class="grid">
    <div class="panel">
      <h2>Beliefs</h2>
      {beliefs_html}
    </div>
    <div class="panel">
      <h2>Open Loops</h2>
      {loops_html}
    </div>
  </section>
</div>
<script>
document.getElementById('capture-form').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const input = document.getElementById('capture-text');
  const status = document.getElementById('capture-status');
  const text = input.value.trim();
  if (!text) return;
  const res = await fetch('/api/inbox', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ text }})
  }});
  if (res.ok) {{
    input.value = '';
    status.textContent = 'Saved to Inbox.';
  }} else {{
    status.textContent = 'Failed to save: ' + (await res.text());
  }}
}});

document.getElementById('search-form').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const q = document.getElementById('search-query').value.trim();
  const box = document.getElementById('search-results');
  if (!q) {{ box.textContent = ''; return; }}
  const res = await fetch('/api/search?q=' + encodeURIComponent(q));
  const data = await res.json();
  if (!Array.isArray(data) || data.length === 0) {{
    box.textContent = 'No matching memories.';
    return;
  }}
  box.textContent = '';
  data.slice(0, 8).forEach((r) => {{
    const row = document.createElement('div');
    row.className = 'record-item';
    const strong = document.createElement('strong');
    strong.textContent = '[' + r.record.sheet + '] ' + r.record.topic;
    row.appendChild(strong);
    row.appendChild(document.createTextNode(': ' + r.record.content));
    box.appendChild(row);
  }});
}});
</script>
</body>
</html>"#,
        status = html_escape(&health.status),
        total = health.total_memories,
        active = health.active_memories,
        tombstoned = health.tombstoned_memories,
        edges = health.edge_count,
        ledger = health.ledger_entries,
        beliefs_html = beliefs_html,
        loops_html = loops_html,
    )
}

/// Serialize `db.health_summary()` as JSON.
pub fn handle_health_json(db: &OyantraDb) -> Result<String, Box<dyn std::error::Error>> {
    let summary = db.health_summary()?;
    Ok(serde_json::to_string(&summary)?)
}

/// Serialize `oyantra_core::hybrid_search(db, query, 20)` as JSON.
pub fn handle_search_json(
    db: &OyantraDb,
    query: &str,
) -> Result<String, Box<dyn std::error::Error>> {
    let results = hybrid_search(db, query, 20)?;
    Ok(serde_json::to_string(&results)?)
}

/// Parse `{"text":"..."}` and write to `"Inbox"` / `"Quick Capture"` as `"Dashboard"`.
pub fn handle_inbox_post(db: &OyantraDb, body: &str) -> Result<String, Box<dyn std::error::Error>> {
    let payload: Value = serde_json::from_str(body)?;
    let text = payload
        .get("text")
        .and_then(|v| v.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or("Missing or empty 'text' field")?;

    let record = db.write_memory("Inbox", "Quick Capture", text, "Dashboard", 6, true)?;
    Ok(json!({ "ok": true, "record": record }).to_string())
}

fn json_header() -> Header {
    Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..]).unwrap()
}

fn html_header() -> Header {
    Header::from_bytes(&b"Content-Type"[..], &b"text/html; charset=utf-8"[..]).unwrap()
}

/// Run the lightweight Oyantra Dashboard HTTP server on `127.0.0.1:<port>`.
pub fn run_ui_server(db: &OyantraDb, port: u16) -> Result<(), Box<dyn std::error::Error>> {
    let addr = format!("127.0.0.1:{port}");
    let server = Server::http(&addr).map_err(|e| format!("Failed to bind {addr}: {e}"))?;
    eprintln!("[Oyantra Dashboard] Listening on http://{addr}");

    for mut req in server.incoming_requests() {
        let method = req.method().clone();
        let url = req.url().to_string();
        let path = url.split('?').next().unwrap_or("/");

        match (method, path) {
            (Method::Get, "/") => {
                let health = db.health_summary()?;
                let beliefs = db.list_sheet("Beliefs", 20)?;
                let open_loops = db.list_sheet("Open Loops", 20)?;
                let html = render_dashboard_html(&health, &beliefs, &open_loops);
                let _ = req.respond(Response::from_string(html).with_header(html_header()));
            }
            (Method::Get, "/api/health") => match handle_health_json(db) {
                Ok(body) => {
                    let _ = req.respond(Response::from_string(body).with_header(json_header()));
                }
                Err(err) => {
                    let body = json!({ "error": err.to_string() }).to_string();
                    let _ = req.respond(
                        Response::from_string(body)
                            .with_status_code(StatusCode(500))
                            .with_header(json_header()),
                    );
                }
            },
            (Method::Get, "/api/search") => {
                let q = extract_query_param(&url, "q");
                match handle_search_json(db, &q) {
                    Ok(body) => {
                        let _ = req.respond(Response::from_string(body).with_header(json_header()));
                    }
                    Err(err) => {
                        let body = json!({ "error": err.to_string() }).to_string();
                        let _ = req.respond(
                            Response::from_string(body)
                                .with_status_code(StatusCode(500))
                                .with_header(json_header()),
                        );
                    }
                }
            }
            (Method::Post, "/api/inbox") => {
                let mut raw = String::new();
                let _ = req.as_reader().read_to_string(&mut raw);
                match handle_inbox_post(db, &raw) {
                    Ok(body) => {
                        let _ = req.respond(
                            Response::from_string(body)
                                .with_status_code(StatusCode(201))
                                .with_header(json_header()),
                        );
                    }
                    Err(err) => {
                        let body = json!({ "error": err.to_string() }).to_string();
                        let _ = req.respond(
                            Response::from_string(body)
                                .with_status_code(StatusCode(400))
                                .with_header(json_header()),
                        );
                    }
                }
            }
            _ => {
                let body = json!({ "error": "Not found" }).to_string();
                let _ = req.respond(
                    Response::from_string(body)
                        .with_status_code(StatusCode(404))
                        .with_header(json_header()),
                );
            }
        }
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temp_db(name: &str) -> (OyantraDb, std::path::PathBuf) {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path = std::env::temp_dir().join(format!("oyantra_ui_{name}_{nanos}.db"));
        let db = OyantraDb::open(&path).expect("open temp db");
        (db, path)
    }

    #[test]
    fn dashboard_html_and_json_helpers_work() {
        let (db, path) = temp_db("helpers");

        db.write_memory(
            "Beliefs",
            "Local-first",
            "Keep data in SQLite WAL",
            "Tester",
            8,
            true,
        )
        .expect("write belief");
        db.write_memory(
            "Open Loops",
            "Pending UI",
            "Verify <script> escaping & amber theme",
            "Tester",
            6,
            true,
        )
        .expect("write loop");

        let inbox_json =
            handle_inbox_post(&db, r#"{"text":"Remember to benchmark hybrid search"}"#)
                .expect("inbox post");
        let inbox_val: Value = serde_json::from_str(&inbox_json).expect("parse inbox response");
        assert_eq!(inbox_val["ok"], true);
        assert_eq!(inbox_val["record"]["sheet"], "Inbox");
        assert_eq!(inbox_val["record"]["topic"], "Quick Capture");
        assert_eq!(inbox_val["record"]["author"], "Dashboard");

        let health_json = handle_health_json(&db).expect("health json");
        let health: HealthSummary = serde_json::from_str(&health_json).expect("parse health");
        assert_eq!(health.status, "healthy");
        assert_eq!(health.active_memories, 3);

        let search_json = handle_search_json(&db, "SQLite").expect("search json");
        let hits: Value = serde_json::from_str(&search_json).expect("parse search");
        assert!(!hits.as_array().unwrap().is_empty());

        assert_eq!(
            extract_query_param("/api/search?foo=1&q=hello+world%21", "q"),
            "hello world!"
        );

        let beliefs = db.list_sheet("Beliefs", 20).expect("list beliefs");
        let open_loops = db.list_sheet("Open Loops", 20).expect("list loops");
        let html = render_dashboard_html(&health, &beliefs, &open_loops);
        assert!(html.contains("Oyantra Memory Dashboard"));
        assert!(html.contains("Local-first"));
        assert!(html.contains("&lt;script&gt; escaping &amp; amber theme"));

        let _ = std::fs::remove_file(path);
    }
}
