use crate::mudra::compute_mudra;
use crate::raksha::{inspect_and_redact, ThreatLevel};
use crate::{OyantraError, Result};
use chrono::Utc;
use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum LifecycleState {
    Active,
    Superseded,
    Tombstoned,
}

impl LifecycleState {
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::Active => "active",
            Self::Superseded => "superseded",
            Self::Tombstoned => "tombstoned",
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryRecord {
    pub id: String,
    pub sheet: String,
    pub topic: String,
    pub content: String,
    pub author: String,
    pub importance: u8,
    pub confidence: f32,
    pub lifecycle: String,
    pub mudra: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SearchResult {
    pub record: MemoryRecord,
    pub score: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GraphEdge {
    pub source_id: String,
    pub target_topic: String,
    pub relation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GraphSnapshot {
    pub nodes: Vec<MemoryRecord>,
    pub edges: Vec<GraphEdge>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HealthSummary {
    pub status: String,
    pub total_memories: usize,
    pub active_memories: usize,
    pub tombstoned_memories: usize,
    pub edge_count: usize,
    pub ledger_entries: usize,
}

/// High-speed local SQLite WAL store for Oyantra (Chitragupta ledger + Sutradhar graph).
pub struct OyantraDb {
    conn: Connection,
}

impl OyantraDb {
    pub fn open(path: impl AsRef<Path>) -> Result<Self> {
        let conn = Connection::open(path)?;
        conn.pragma_update(None, "journal_mode", "WAL")?;
        conn.pragma_update(None, "synchronous", "NORMAL")?;
        conn.busy_timeout(std::time::Duration::from_secs(5))?;

        conn.execute_batch(
            r#"
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                sheet TEXT NOT NULL,
                topic TEXT NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL,
                importance INTEGER NOT NULL DEFAULT 5,
                confidence REAL NOT NULL DEFAULT 0.9,
                lifecycle TEXT NOT NULL DEFAULT 'active',
                mudra TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_memories_sheet_lifecycle
                ON memories(sheet, lifecycle);
            CREATE INDEX IF NOT EXISTS idx_memories_topic
                ON memories(topic);

            CREATE TABLE IF NOT EXISTS edges (
                source_id TEXT NOT NULL,
                target_topic TEXT NOT NULL,
                relation TEXT NOT NULL DEFAULT 'wikilink',
                PRIMARY KEY (source_id, target_topic, relation)
            );

            CREATE TABLE IF NOT EXISTS ledger (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                operation TEXT NOT NULL,
                sheet TEXT NOT NULL,
                topic TEXT NOT NULL,
                author TEXT NOT NULL,
                mudra TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );
            "#,
        )?;
        Ok(Self { conn })
    }

    /// Single-trusted-writer write path: Raksha inspection -> Tombstone guard -> Mudra seal -> WAL commit -> Ledger audit.
    pub fn write_memory(
        &self,
        sheet: &str,
        topic: &str,
        content: &str,
        author: &str,
        importance: u8,
        is_user_direct: bool,
    ) -> Result<MemoryRecord> {
        let verdict = inspect_and_redact(content, is_user_direct);
        if verdict.threat_level == ThreatLevel::Confirmed {
            return Err(OyantraError::SecurityBlocked(
                verdict.reason.unwrap_or_else(|| "Injection detected".into()),
            ));
        }

        // Check tombstone conflict on exact same topic + content
        let tombstoned: i64 = self.conn.query_row(
            "SELECT COUNT(*) FROM memories WHERE sheet = ?1 AND topic = ?2 AND content = ?3 AND lifecycle = 'tombstoned'",
            params![sheet, topic, verdict.sanitized_content],
            |r| r.get(0),
        )?;
        if tombstoned > 0 {
            return Err(OyantraError::TombstoneConflict(format!(
                "Topic '{topic}' position is tombstoned"
            )));
        }

        let id = uuid::Uuid::new_v4().to_string();
        let now = Utc::now().to_rfc3339();
        let mudra = compute_mudra(sheet, topic, &verdict.sanitized_content, author, &now);
        let imp = importance.clamp(1, 10);

        self.conn.execute(
            "INSERT INTO memories (id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, 'active', ?8, ?9)",
            params![id, sheet, topic, verdict.sanitized_content, author, imp, 0.95f32, mudra, now],
        )?;

        self.conn.execute(
            "INSERT INTO ledger (operation, sheet, topic, author, mudra, timestamp)
             VALUES ('WRITE', ?1, ?2, ?3, ?4, ?5)",
            params![sheet, topic, author, mudra, now],
        )?;

        Ok(MemoryRecord {
            id,
            sheet: sheet.to_string(),
            topic: topic.to_string(),
            content: verdict.sanitized_content,
            author: author.to_string(),
            importance: imp,
            confidence: 0.95,
            lifecycle: "active".to_string(),
            mudra,
            updated_at: now,
        })
    }

    /// Topic-scoped soft-deletion (tombstone) with audit log entry.
    pub fn tombstone_topic(&self, sheet: &str, topic: &str, author: &str) -> Result<usize> {
        let now = Utc::now().to_rfc3339();
        let count = self.conn.execute(
            "UPDATE memories SET lifecycle = 'tombstoned', updated_at = ?1 WHERE sheet = ?2 AND topic = ?3 AND lifecycle != 'tombstoned'",
            params![now, sheet, topic],
        )?;
        if count > 0 {
            let mudra = compute_mudra(sheet, topic, "[TOMBSTONE]", author, &now);
            self.conn.execute(
                "INSERT INTO ledger (operation, sheet, topic, author, mudra, timestamp) VALUES ('TOMBSTONE', ?1, ?2, ?3, ?4, ?5)",
                params![sheet, topic, author, mudra, now],
            )?;
        }
        Ok(count)
    }

    /// Search active memories with importance-weighted scoring.
    pub fn search(&self, query: &str, limit: usize) -> Result<Vec<SearchResult>> {
        let pattern = format!("%{}%", query.to_lowercase());
        let mut stmt = self.conn.prepare(
            "SELECT id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at
             FROM memories
             WHERE lifecycle = 'active' AND (LOWER(topic) LIKE ?1 OR LOWER(content) LIKE ?1)
             ORDER BY importance DESC, updated_at DESC
             LIMIT ?2",
        )?;

        let rows = stmt.query_map(params![pattern, limit as i64], |r| {
            let imp: u8 = r.get(5)?;
            Ok(SearchResult {
                record: MemoryRecord {
                    id: r.get(0)?,
                    sheet: r.get(1)?,
                    topic: r.get(2)?,
                    content: r.get(3)?,
                    author: r.get(4)?,
                    importance: imp,
                    confidence: r.get(6)?,
                    lifecycle: r.get(7)?,
                    mudra: r.get(8)?,
                    updated_at: r.get(9)?,
                },
                score: 1.0 + (imp as f64) * 0.1,
            })
        })?;

        let mut results = Vec::new();
        for item in rows {
            results.push(item?);
        }
        Ok(results)
    }

    /// Upsert a Markdown note record and refresh its outgoing Sutradhar wikilink edges.
    pub fn upsert_note_record(
        &self,
        id: &str,
        sheet: &str,
        topic: &str,
        content: &str,
        author: &str,
        importance: u8,
        confidence: f32,
        lifecycle: &str,
        mudra: &str,
        updated_at: &str,
        wikilinks: &[String],
    ) -> Result<()> {
        let verdict = inspect_and_redact(content, true);
        self.conn.execute(
            "INSERT INTO memories (id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10)
             ON CONFLICT(id) DO UPDATE SET
                sheet = excluded.sheet,
                topic = excluded.topic,
                content = excluded.content,
                author = excluded.author,
                importance = excluded.importance,
                confidence = excluded.confidence,
                lifecycle = excluded.lifecycle,
                mudra = excluded.mudra,
                updated_at = excluded.updated_at",
            params![
                id,
                sheet,
                topic,
                verdict.sanitized_content,
                author,
                importance.clamp(1, 10),
                confidence,
                lifecycle,
                mudra,
                updated_at
            ],
        )?;

        self.conn
            .execute("DELETE FROM edges WHERE source_id = ?1", params![id])?;
        for target in wikilinks {
            self.conn.execute(
                "INSERT OR IGNORE INTO edges (source_id, target_topic, relation) VALUES (?1, ?2, 'wikilink')",
                params![id, target],
            )?;
        }
        Ok(())
    }

    /// List all active memory records across all sheets.
    pub fn list_all_active(&self) -> Result<Vec<MemoryRecord>> {
        let mut stmt = self.conn.prepare(
            "SELECT id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at
             FROM memories
             WHERE lifecycle = 'active'
             ORDER BY sheet ASC, importance DESC, updated_at DESC",
        )?;
        let rows = stmt.query_map([], |r| {
            Ok(MemoryRecord {
                id: r.get(0)?,
                sheet: r.get(1)?,
                topic: r.get(2)?,
                content: r.get(3)?,
                author: r.get(4)?,
                importance: r.get(5)?,
                confidence: r.get(6)?,
                lifecycle: r.get(7)?,
                mudra: r.get(8)?,
                updated_at: r.get(9)?,
            })
        })?;
        let mut out = Vec::new();
        for row in rows {
            out.push(row?);
        }
        Ok(out)
    }

    /// List active memory records in a given sheet.
    pub fn list_sheet(&self, sheet: &str, limit: usize) -> Result<Vec<MemoryRecord>> {
        let mut stmt = self.conn.prepare(
            "SELECT id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at
             FROM memories
             WHERE sheet = ?1 AND lifecycle = 'active'
             ORDER BY importance DESC, updated_at DESC
             LIMIT ?2",
        )?;
        let rows = stmt.query_map(params![sheet, limit as i64], |r| {
            Ok(MemoryRecord {
                id: r.get(0)?,
                sheet: r.get(1)?,
                topic: r.get(2)?,
                content: r.get(3)?,
                author: r.get(4)?,
                importance: r.get(5)?,
                confidence: r.get(6)?,
                lifecycle: r.get(7)?,
                mudra: r.get(8)?,
                updated_at: r.get(9)?,
            })
        })?;
        let mut out = Vec::new();
        for row in rows {
            out.push(row?);
        }
        Ok(out)
    }

    /// Return all active notes that link to `topic` via `[[topic]]` (Obsidian Backlinks).
    pub fn get_backlinks(&self, topic: &str) -> Result<Vec<MemoryRecord>> {
        let mut stmt = self.conn.prepare(
            "SELECT m.id, m.sheet, m.topic, m.content, m.author, m.importance, m.confidence, m.lifecycle, m.mudra, m.updated_at
             FROM memories m
             INNER JOIN edges e ON e.source_id = m.id
             WHERE LOWER(e.target_topic) = LOWER(?1) AND m.lifecycle = 'active'
             ORDER BY m.importance DESC, m.updated_at DESC",
        )?;
        let rows = stmt.query_map(params![topic], |r| {
            Ok(MemoryRecord {
                id: r.get(0)?,
                sheet: r.get(1)?,
                topic: r.get(2)?,
                content: r.get(3)?,
                author: r.get(4)?,
                importance: r.get(5)?,
                confidence: r.get(6)?,
                lifecycle: r.get(7)?,
                mudra: r.get(8)?,
                updated_at: r.get(9)?,
            })
        })?;
        let mut out = Vec::new();
        for row in rows {
            out.push(row?);
        }
        Ok(out)
    }

    /// Return all active nodes and edges for the Sutradhar Knowledge Graph.
    pub fn get_graph(&self) -> Result<GraphSnapshot> {
        let mut node_stmt = self.conn.prepare(
            "SELECT id, sheet, topic, content, author, importance, confidence, lifecycle, mudra, updated_at
             FROM memories WHERE lifecycle = 'active' ORDER BY importance DESC",
        )?;
        let node_rows = node_stmt.query_map([], |r| {
            Ok(MemoryRecord {
                id: r.get(0)?,
                sheet: r.get(1)?,
                topic: r.get(2)?,
                content: r.get(3)?,
                author: r.get(4)?,
                importance: r.get(5)?,
                confidence: r.get(6)?,
                lifecycle: r.get(7)?,
                mudra: r.get(8)?,
                updated_at: r.get(9)?,
            })
        })?;
        let mut nodes = Vec::new();
        for n in node_rows {
            nodes.push(n?);
        }

        let mut edge_stmt = self
            .conn
            .prepare("SELECT source_id, target_topic, relation FROM edges")?;
        let edge_rows = edge_stmt.query_map([], |r| {
            Ok(GraphEdge {
                source_id: r.get(0)?,
                target_topic: r.get(1)?,
                relation: r.get(2)?,
            })
        })?;
        let mut edges = Vec::new();
        for e in edge_rows {
            edges.push(e?);
        }

        Ok(GraphSnapshot { nodes, edges })
    }

    /// Return system health counts from SQLite WAL.
    pub fn health_summary(&self) -> Result<HealthSummary> {
        let total: i64 = self
            .conn
            .query_row("SELECT COUNT(*) FROM memories", [], |r| r.get(0))?;
        let active: i64 = self.conn.query_row(
            "SELECT COUNT(*) FROM memories WHERE lifecycle = 'active'",
            [],
            |r| r.get(0),
        )?;
        let tombstoned: i64 = self.conn.query_row(
            "SELECT COUNT(*) FROM memories WHERE lifecycle = 'tombstoned'",
            [],
            |r| r.get(0),
        )?;
        let edges: i64 = self
            .conn
            .query_row("SELECT COUNT(*) FROM edges", [], |r| r.get(0))?;
        let ledger: i64 = self
            .conn
            .query_row("SELECT COUNT(*) FROM ledger", [], |r| r.get(0))?;

        Ok(HealthSummary {
            status: "healthy".to_string(),
            total_memories: total as usize,
            active_memories: active as usize,
            tombstoned_memories: tombstoned as usize,
            edge_count: edges as usize,
            ledger_entries: ledger as usize,
        })
    }
}
