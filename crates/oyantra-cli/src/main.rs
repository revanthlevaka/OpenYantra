mod proxy;

use clap::{Parser, Subcommand};
use oyantra_core::{
    analyze_drift, compile_context, detect_default_provider, export_to_ods, hybrid_search,
    route_prompt, run_nidra_dream, scan_anchors, OyantraDb, VaultEngine,
};
use oyantra_sync_core::{decrypt_record, derive_master_key, encrypt_record, EncryptedEnvelope};
use serde_json::json;
use std::io::{self, BufRead, Write};
use std::path::PathBuf;

#[derive(Parser)]
#[command(name = "yantra", version = "1.0.0", about = "Oyantra -- Local-First Markdown PKM + Governed AI Memory")]
struct Cli {
    #[arg(long, default_value = "oyantra.db")]
    db: PathBuf,
    #[arg(long, default_value = "Vault")]
    vault: PathBuf,
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Capture a note or memory through Chitragupta + Raksha
    Inbox { text: String },
    /// Write a governed belief or decision
    Believe { topic: String, position: String },
    /// Search active memories (excludes tombstoned/superseded)
    Search { query: String, #[arg(short, long, default_value_t = 10)] limit: usize },
    /// Soft-delete (tombstone) a topic
    Tombstone { sheet: String, topic: String },
    /// Sync Markdown Vault (.md) into SQLite WAL + Sutradhar graph
    Sync,
    /// Generate today's Daily Note (Daily/YYYY-MM-DD.md)
    Daily,
    /// Show backlinks for a topic
    Backlinks { topic: String },
    /// Output Sutradhar Knowledge Graph JSON
    Graph,
    /// Show system health summary
    Health,
    /// Export active memories to ISO/IEC 26300 .ods spreadsheet
    Export { #[arg(long, default_value = "chitrapat.ods")] out: PathBuf },
    /// Run Nidra offline memory consolidation (defaults to Apple Foundation Model on macOS)
    Dream,
    /// Show active default Local AI provider
    Ai,
    /// Zero-retention Apical Arbor subspace routing
    Route { prompt: String, #[arg(short, long, default_value_t = 3)] top_k: usize },
    /// Compile token-budgeted Sutra Markdown context
    Context { query: String, #[arg(short, long, default_value_t = 512)] budget: usize },
    /// Run Nidra-Vichara Cognitive Drift contradiction scan
    Drift,
    /// Scan repository for @yantra code anchors
    Anchor { #[arg(long, default_value = ".")] root: PathBuf },
    /// Start Prana Transparent Memory Gateway (OpenAI-compatible proxy)
    Proxy {
        #[arg(long, default_value_t = 7332)]
        port: u16,
        #[arg(long, default_value = "https://api.openai.com/v1")]
        upstream: String,
        #[arg(long, default_value_t = 512)]
        budget: usize,
    },
    /// Push encrypted active memories to Oyantra E2EE Cloud Relay
    CloudPush {
        #[arg(long, default_value = "http://127.0.0.1:7333")]
        relay: String,
        #[arg(long, default_value = "default")]
        vault_id: String,
        #[arg(long)]
        passphrase: String,
    },
    /// Pull and decrypt deltas from Oyantra E2EE Cloud Relay
    CloudPull {
        #[arg(long, default_value = "http://127.0.0.1:7333")]
        relay: String,
        #[arg(long, default_value = "default")]
        vault_id: String,
        #[arg(long)]
        passphrase: String,
        #[arg(long, default_value_t = 0)]
        since: u64,
    },
    /// Run native JSON-RPC stdio MCP server for Claude Desktop & Cursor
    Mcp,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let cli = Cli::parse();
    let db = OyantraDb::open(&cli.db)?;
    let vault = VaultEngine::new(&cli.vault)?;

    match cli.command {
        Commands::Inbox { text } => {
            let rec = db.write_memory("Inbox", "Quick Capture", &text, "User", 6, true)?;
            vault.write_note("Inbox", &rec.id, "Inbox", "Quick Capture", &rec.content, "User", 6, vec![])?;
            println!("Captured [{}] {}", rec.mudra, rec.id);
        }
        Commands::Believe { topic, position } => {
            let rec = db.write_memory("Beliefs", &topic, &position, "User", 8, true)?;
            vault.write_note("Beliefs", &topic, "Beliefs", &topic, &rec.content, "User", 8, vec![])?;
            println!("Recorded belief '{}' [{}]", rec.topic, rec.mudra);
        }
        Commands::Search { query, limit } => {
            let hits = hybrid_search(&db, &query, limit)?;
            println!("{}", serde_json::to_string_pretty(&hits)?);
        }
        Commands::Tombstone { sheet, topic } => {
            let count = db.tombstone_topic(&sheet, &topic, "User")?;
            println!("Tombstoned {count} record(s) for '{topic}' in '{sheet}'");
        }
        Commands::Sync => {
            let synced = vault.sync_to_db(&db)?;
            println!("Synced {synced} Markdown note(s) to oyantra.db");
        }
        Commands::Daily => {
            let note = vault.generate_daily_note(&db)?;
            println!("Generated Daily Note: {}", note.path.display());
        }
        Commands::Backlinks { topic } => {
            let links = db.get_backlinks(&topic)?;
            println!("{}", serde_json::to_string_pretty(&links)?);
        }
        Commands::Graph => {
            let graph = db.get_graph()?;
            println!("{}", serde_json::to_string_pretty(&graph)?);
        }
        Commands::Health => {
            let health = db.health_summary()?;
            println!("{}", serde_json::to_string_pretty(&health)?);
        }
        Commands::Export { out } => {
            let count = export_to_ods(&db, &out)?;
            println!("Exported {count} active record(s) to {}", out.display());
        }
        Commands::Dream => {
            let report = run_nidra_dream(&db)?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Commands::Ai => {
            let status = detect_default_provider();
            println!("{}", serde_json::to_string_pretty(&status)?);
        }
        Commands::Route { prompt, top_k } => {
            let sheets = route_prompt(&prompt, top_k);
            println!("{}", serde_json::to_string_pretty(&sheets)?);
        }
        Commands::Context { query, budget } => {
            let compiled = compile_context(&db, &query, budget)?;
            println!("{}", compiled.markdown);
        }
        Commands::Drift => {
            let report = analyze_drift(&db)?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Commands::Anchor { root } => {
            let report = scan_anchors(root, &db)?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Commands::Proxy { port, upstream, budget } => {
            proxy::run_proxy(&db, port, &upstream, budget)?;
        }
        Commands::CloudPush { relay, vault_id, passphrase } => {
            let key = derive_master_key(passphrase.as_bytes(), b"oyantra-vault-salt-v1")?;
            let records = db.list_all_active()?;
            let url = format!("{}/v1/vaults/{}/deltas", relay.trim_end_matches('/'), vault_id);
            let head_text = ureq::get(&format!("{url}?since=0")).call()?.into_string()?;
            let head_json: serde_json::Value = serde_json::from_str(&head_text)?;
            let base_seq = head_json
                .get("deltas")
                .and_then(|d| d.as_array())
                .and_then(|arr| arr.last())
                .and_then(|item| item.get("seq_id"))
                .and_then(|v| v.as_u64())
                .unwrap_or(0);
            let mut pushed = 0usize;
            for (idx, rec) in records.iter().enumerate() {
                let pt = serde_json::to_vec(rec)?;
                let env = encrypt_record(&key, &vault_id, base_seq + (idx + 1) as u64, &pt)?;
                let body = json!({ "nonce": env.nonce.to_vec(), "ciphertext": env.ciphertext });
                ureq::post(&url)
                    .set("Content-Type", "application/json")
                    .send_string(&body.to_string())?;
                pushed += 1;
            }
            println!("Encrypted & pushed {pushed} record(s) to {url}");
        }
        Commands::CloudPull { relay, vault_id, passphrase, since } => {
            let key = derive_master_key(passphrase.as_bytes(), b"oyantra-vault-salt-v1")?;
            let url = format!("{}/v1/vaults/{}/deltas?since={since}", relay.trim_end_matches('/'), vault_id);
            let resp_text = ureq::get(&url).call()?.into_string()?;
            let resp: serde_json::Value = serde_json::from_str(&resp_text)?;
            let mut pulled = 0usize;
            if let Some(items) = resp.get("deltas").and_then(|d| d.as_array()) {
                for item in items {
                    let seq_id = item.get("seq_id").and_then(|v| v.as_u64()).unwrap_or(0);
                    let nonce_vec: Vec<u8> = serde_json::from_value(item.get("nonce").cloned().unwrap_or(json!([])))?;
                    let ct: Vec<u8> = serde_json::from_value(item.get("ciphertext").cloned().unwrap_or(json!([])))?;
                    if nonce_vec.len() == 24 {
                        let mut nonce = [0u8; 24];
                        nonce.copy_from_slice(&nonce_vec);
                        let env = EncryptedEnvelope { vault_id: vault_id.clone(), seq_id, nonce, ciphertext: ct };
                        if let Ok(pt) = decrypt_record(&key, &env) {
                            if let Ok(rec) = serde_json::from_slice::<oyantra_core::MemoryRecord>(&pt) {
                                db.upsert_note_record(&rec.id, &rec.sheet, &rec.topic, &rec.content, &rec.author, rec.importance, rec.confidence, &rec.lifecycle, &rec.mudra, &rec.updated_at, &[])?;
                                pulled += 1;
                            }
                        }
                    }
                }
            }
            println!("Pulled & decrypted {pulled} record(s) from {url}");
        }
        Commands::Mcp => run_mcp_stdio(&db)?,
    }
    Ok(())
}

fn run_mcp_stdio(db: &OyantraDb) -> io::Result<()> {
    let stdin = io::stdin();
    let mut stdout = io::stdout();
    for line in stdin.lock().lines() {
        let line = line?;
        if line.trim().is_empty() {
            continue;
        }
        let req: serde_json::Value = match serde_json::from_str(&line) {
            Ok(v) => v,
            Err(_) => continue,
        };
        let Some(id) = req.get("id").cloned() else {
            // JSON-RPC 2.0 notifications (e.g. notifications/initialized) do not receive a response.
            continue;
        };
        let method = req.get("method").and_then(|m| m.as_str()).unwrap_or("");
        let resp = match method {
            "initialize" => json!({
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": { "name": "oyantra-mcp", "version": "1.0.0" },
                    "capabilities": { "tools": {} }
                }
            }),
            "tools/list" => json!({
                "jsonrpc": "2.0",
                "id": id,
                "result": {
                    "tools": [
                        { "name": "yantra_search", "description": "Search active Oyantra memories" },
                        { "name": "yantra_write", "description": "Write governed memory through Raksha & Chitragupta" }
                    ]
                }
            }),
            "tools/call" => {
                let name = req.pointer("/params/name").and_then(|v| v.as_str()).unwrap_or("");
                if name == "yantra_search" {
                    let q = req.pointer("/params/arguments/query").and_then(|v| v.as_str()).unwrap_or("");
                    let hits = db.search(q, 10).unwrap_or_default();
                    json!({ "jsonrpc": "2.0", "id": id, "result": { "content": [{ "type": "text", "text": serde_json::to_string(&hits).unwrap_or_default() }] } })
                } else if name == "yantra_write" {
                    let sheet = req.pointer("/params/arguments/sheet").and_then(|v| v.as_str()).unwrap_or("Inbox");
                    let topic = req.pointer("/params/arguments/topic").and_then(|v| v.as_str()).unwrap_or("Note");
                    let content = req.pointer("/params/arguments/content").and_then(|v| v.as_str()).unwrap_or("");
                    match db.write_memory(sheet, topic, content, "MCP-Agent", 6, false) {
                        Ok(rec) => json!({ "jsonrpc": "2.0", "id": id, "result": { "content": [{ "type": "text", "text": rec.mudra }] } }),
                        Err(e) => json!({ "jsonrpc": "2.0", "id": id, "error": { "code": -32000, "message": e.to_string() } }),
                    }
                } else {
                    json!({ "jsonrpc": "2.0", "id": id, "error": { "code": -32601, "message": "Unknown tool" } })
                }
            }
            _ => json!({ "jsonrpc": "2.0", "id": id, "result": {} }),
        };
        writeln!(stdout, "{}", resp)?;
        stdout.flush()?;
    }
    Ok(())
}
