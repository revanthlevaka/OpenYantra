use oyantra_core::{compile_context, OyantraDb};
use serde_json::{json, Value};
use std::io::Read;
use tiny_http::{Header, Response, Server};

/// Run the Prana Transparent Memory Gateway (`http://127.0.0.1:<port>/v1/chat/completions`).
/// Injects Sutra-compiled Oyantra context into system prompts before forwarding upstream.
pub fn run_proxy(db: &OyantraDb, port: u16, upstream: &str, budget: usize) -> Result<(), Box<dyn std::error::Error>> {
    let addr = format!("127.0.0.1:{port}");
    let server = Server::http(&addr).map_err(|e| format!("Failed to bind {addr}: {e}"))?;
    eprintln!("[Prana Gateway] Listening on http://{addr}/v1 -> {upstream}");

    for mut req in server.incoming_requests() {
        let url = req.url().to_string();
        if url == "/health" {
            let body = json!({ "status": "online", "port": port, "upstream": upstream }).to_string();
            let _ = req.respond(Response::from_string(body).with_header(
                Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..]).unwrap(),
            ));
            continue;
        }

        if url == "/v1/chat/completions" {
            let mut raw = String::new();
            let _ = req.as_reader().read_to_string(&mut raw);
            let mut payload: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));

            // Extract latest user message for JIT context injection
            let user_prompt = payload
                .get("messages")
                .and_then(|m| m.as_array())
                .and_then(|arr| {
                    arr.iter()
                        .rev()
                        .find(|msg| msg.get("role").and_then(|r| r.as_str()) == Some("user"))
                        .and_then(|msg| msg.get("content").and_then(|c| c.as_str()))
                })
                .unwrap_or("");

            if !user_prompt.is_empty() {
                if let Ok(compiled) = compile_context(db, user_prompt, budget) {
                    if compiled.packed_count > 0 {
                        if let Some(msgs) = payload.get_mut("messages").and_then(|m| m.as_array_mut()) {
                            msgs.insert(
                                0,
                                json!({
                                    "role": "system",
                                    "content": format!("<oyantra-context>\n{}\n</oyantra-context>", compiled.markdown)
                                }),
                            );
                        }
                    }
                }
            }

            let target = format!("{}/chat/completions", upstream.trim_end_matches('/'));
            let mut ureq_req = ureq::post(&target).set("Content-Type", "application/json");
            for h in req.headers() {
                if h.field.as_str().as_str().eq_ignore_ascii_case("authorization") {
                    ureq_req = ureq_req.set("Authorization", h.value.as_str());
                }
            }

            match ureq_req.send_string(&payload.to_string()) {
                Ok(resp) => {
                    let text = resp.into_string().unwrap_or_default();
                    let _ = req.respond(Response::from_string(text).with_header(
                        Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..]).unwrap(),
                    ));
                }
                Err(e) => {
                    let err_body = json!({ "error": { "message": e.to_string() } }).to_string();
                    let _ = req.respond(Response::from_string(err_body).with_status_code(502));
                }
            }
            continue;
        }

        let _ = req.respond(Response::from_string(r#"{"error":"not_found"}"#).with_status_code(404));
    }
    Ok(())
}
