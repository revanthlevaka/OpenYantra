use oyantra_relay::RelayStore;
use serde::Deserialize;
use serde_json::json;
use std::io::Read;
use std::sync::{Arc, Mutex};
use tiny_http::{Header, Method, Response, Server};

#[derive(Deserialize)]
struct PushBody {
    nonce: Vec<u8>,
    ciphertext: Vec<u8>,
}

fn json_header() -> Header {
    Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..]).unwrap()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let addr = std::env::var("OYANTRA_RELAY_ADDR").unwrap_or_else(|_| "127.0.0.1:7333".into());
    let db_path = std::env::var("OYANTRA_RELAY_DB").unwrap_or_else(|_| "relay.db".into());
    let store = Arc::new(Mutex::new(RelayStore::open(db_path)?));
    let server = Server::http(&addr).map_err(|e| format!("Failed to bind {addr}: {e}"))?;

    eprintln!("[Oyantra E2EE Relay] Listening on http://{addr}");

    for mut req in server.incoming_requests() {
        let url = req.url().to_string();
        if url == "/health" {
            let body = json!({ "status": "ok", "zero_knowledge": true }).to_string();
            let _ = req.respond(Response::from_string(body).with_header(json_header()));
            continue;
        }

        if let Some(rest) = url.strip_prefix("/v1/vaults/") {
            let (vault_part, query_part) = rest.split_once('?').unwrap_or((rest, ""));
            if let Some(vault_id) = vault_part.strip_suffix("/deltas") {
                match req.method() {
                    Method::Post => {
                        let mut raw = String::new();
                        let _ = req.as_reader().read_to_string(&mut raw);
                        if let Ok(body) = serde_json::from_str::<PushBody>(&raw) {
                            let mut s = store.lock().unwrap();
                            match s.push_envelope(vault_id, &body.nonce, &body.ciphertext) {
                                Ok(seq) => {
                                    let res = json!({ "vault_id": vault_id, "seq_id": seq }).to_string();
                                    let _ = req.respond(Response::from_string(res).with_header(json_header()));
                                }
                                Err(e) => {
                                    let _ = req.respond(Response::from_string(json!({ "error": e.to_string() }).to_string()).with_status_code(500));
                                }
                            }
                        } else {
                            let _ = req.respond(Response::from_string(r#"{"error":"invalid_payload"}"#).with_status_code(400));
                        }
                        continue;
                    }
                    Method::Get => {
                        let since: u64 = query_part
                            .split('&')
                            .find_map(|kv| kv.strip_prefix("since="))
                            .and_then(|v| v.parse().ok())
                            .unwrap_or(0);
                        let s = store.lock().unwrap();
                        match s.pull_envelopes(vault_id, since) {
                            Ok(items) => {
                                let res = json!({ "vault_id": vault_id, "deltas": items }).to_string();
                                let _ = req.respond(Response::from_string(res).with_header(json_header()));
                            }
                            Err(e) => {
                                let _ = req.respond(Response::from_string(json!({ "error": e.to_string() }).to_string()).with_status_code(500));
                            }
                        }
                        continue;
                    }
                    _ => {}
                }
            }
        }

        let _ = req.respond(Response::from_string(r#"{"error":"not_found"}"#).with_status_code(404));
    }
    Ok(())
}
