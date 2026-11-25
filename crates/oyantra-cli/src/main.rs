use clap::{Parser, Subcommand};
use oyantra_core::{
    detect_default_provider, export_to_ods, run_nidra_dream, OyantraDb, VaultEngine,
};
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
            let hits = db.search(&query, limit)?;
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
