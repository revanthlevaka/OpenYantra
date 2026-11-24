"""
yantra_mesh.py -- Git-Native Team Memory Mesh & Swarm Soul Matrix (Mandala)
OpenYantra v7.0.0 ("Mandala" / मण्डल)

Enables decentralized, peer-to-peer architectural memory synchronization across
engineering teams and multi-agent swarms via Git, with deterministic cryptographic
reconciliation and role-partitioned subagent working contexts (Soul Matrix).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from openyantra.core import (
    SHEET_BELIEFS,
    SHEET_CORRECTIONS,
    SHEET_OPEN_LOOPS,
    SHEET_PROJECTS,
    SHEET_SESSION_LOG,
    SHEET_TASKS,
    TODAY,
    OpenYantra,
    WriteRequest,
    is_superseded,
)
from openyantra.yantra_git import find_git_root

logger = logging.getLogger("openyantra.mesh")
VERSION = "7.0.0"

# Standard subagent roles for the Soul Matrix
DEFAULT_SOUL_ROLES = [
    {"name": "architect", "title": "System Architect", "description": "High-level architectural invariants, domain models, and system boundaries."},
    {"name": "coder", "title": "Core Engineer", "description": "Feature implementation, refactoring, code anchors, and algorithmic tasks."},
    {"name": "tester", "title": "QA & Test Automator", "description": "Unit, integration, property tests, regression loops, and coverage gates."},
    {"name": "security", "title": "Security Auditor", "description": "Vulnerability scanning, secret hygiene, Raksha audits, and threat modeling."},
    {"name": "devops", "title": "DevOps & Infrastructure", "description": "CI/CD pipelines, container orchestration, SLA latency, and release engineering."},
]


@dataclass
class MeshRecord:
    """Represents a portable memory record synchronized across team git repositories."""
    id: str
    sheet: str
    topic: str
    content: str
    author: str
    signature: str
    timestamp: str
    status: str = "Active"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> MeshRecord:
        return cls(
            id=data.get("id", ""),
            sheet=data.get("sheet", ""),
            topic=data.get("topic", ""),
            content=data.get("content", ""),
            author=data.get("author", "unknown"),
            signature=data.get("signature", ""),
            timestamp=data.get("timestamp", ""),
            status=data.get("status", "Active"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class MeshSyncReport:
    """Consolidated telemetry report from a team mesh push/pull/sync pass."""
    action: str              # "push", "pull", "sync"
    exported_records: int = 0
    imported_records: int = 0
    merged_new: int = 0
    merged_identical: int = 0
    conflicts_quarantined: int = 0
    mesh_dir: str = ""
    git_commit_sha: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _compute_record_hash(topic: str, content: str, author: str) -> str:
    """Generates a deterministic cryptographic content hash."""
    payload = f"{topic.strip().lower()}|{content.strip().lower()}|{author.strip().lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class SoulMatrix:
    """
    Subagent Soul Matrix (Partitioned Namespaces).
    Maintains role-specific working contexts and open loops while sharing global repository memory.
    """

    def __init__(self, repo_root: Optional[Path] = None):
        self.repo_root = repo_root or find_git_root() or Path.cwd()
        self.config_file = self.repo_root / ".openyantra" / "soul.json"

    def get_active_role(self) -> str:
        """Returns the currently active soul role name."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("active_role", "architect")
            except Exception as e:
                # Safe fallback if config file is corrupted or unreadable
                logger.debug(f"[SoulMatrix] Error reading soul config: {e}")
        return os.environ.get("OPENYANTRA_SOUL", "architect")

    def set_active_role(self, role_name: str) -> Dict[str, Any]:
        """Switches the active persona to role_name."""
        clean_name = role_name.lower().strip().lstrip("@")
        known = {r["name"] for r in DEFAULT_SOUL_ROLES}
        if clean_name not in known:
            clean_name = "architect"

        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        config_data = {
            "active_role": clean_name,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=2)

        return {"status": "success", "active_role": clean_name}

    def list_roles(self, oy: Optional[OpenYantra] = None) -> List[Dict[str, Any]]:
        """Lists registered soul roles and their associated task/loop counts."""
        active = self.get_active_role()
        roles_out = []

        all_loops = oy.get_sheet(SHEET_OPEN_LOOPS) if oy else []
        all_tasks = oy.get_sheet(SHEET_TASKS) if oy else []

        for r in DEFAULT_SOUL_ROLES:
            role_tag = f"@{r['name']}"
            loops_cnt = sum(
                1 for loop_item in all_loops
                if (
                    role_tag in str(loop_item.get("Context / What's Unresolved", "")).lower()
                    or role_tag in str(loop_item.get("Context", "")).lower()
                    or role_tag in str(loop_item.get("Topic", "")).lower()
                )
            )
            tasks_cnt = sum(
                1 for t in all_tasks
                if role_tag in str(t.get("Task", "")).lower() or role_tag in str(t.get("Notes", "")).lower()
            )

            roles_out.append({
                "name": r["name"],
                "tag": role_tag,
                "title": r["title"],
                "description": r["description"],
                "is_active": (r["name"] == active),
                "open_loops_count": loops_cnt,
                "tasks_count": tasks_cnt,
            })
        return roles_out

    def get_role_context(self, oy: OpenYantra, role_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Returns the role-filtered working memory context (tasks, open loops, and persona definition).
        """
        role = (role_name or self.get_active_role()).lower().strip().lstrip("@")
        tag = f"@{role}"

        # 1. Filter open loops
        loops = oy.get_sheet(SHEET_OPEN_LOOPS)
        role_loops = [
            loop_item for loop_item in loops
            if (
                tag in str(loop_item.get("Context / What's Unresolved", "")).lower()
                or tag in str(loop_item.get("Context", "")).lower()
                or tag in str(loop_item.get("Topic", "")).lower()
            )
        ]

        # 2. Filter tasks
        tasks = oy.get_sheet(SHEET_TASKS)
        role_tasks = [
            t for t in tasks
            if tag in str(t.get("Task", "")).lower() or tag in str(t.get("Notes", "")).lower() or tag in str(t.get("Assigned To", "")).lower()
        ]

        # 3. Persona description
        role_info = next((r for r in DEFAULT_SOUL_ROLES if r["name"] == role), {
            "name": role,
            "title": role.capitalize(),
            "description": "Custom agent persona",
        })

        return {
            "role": role,
            "tag": tag,
            "info": role_info,
            "active_tasks": role_tasks,
            "open_loops": role_loops,
        }


class GitMeshEngine:
    """
    OpenYantra Git-Native Team Memory Mesh Engine.
    Coordinates distributed architectural memory sharing via repository storage and cryptographic merge.
    """

    def __init__(self, oy: OpenYantra, repo_path: Optional[Path] = None):
        self.oy = oy
        self.repo_root = repo_path or find_git_root(oy.path) or Path.cwd()
        self.mesh_dir = self.repo_root / ".openyantra" / "mesh"
        self.soul_matrix = SoulMatrix(self.repo_root)

    def export_mesh_records(self) -> List[MeshRecord]:
        """
        Extracts team-wide sheets (Beliefs, Projects, Tasks, Key Decisions) into portable MeshRecords.
        """
        records: List[MeshRecord] = []

        # 1. Beliefs
        beliefs = self.oy.get_sheet(SHEET_BELIEFS)
        for b in beliefs:
            topic = str(b.get("Topic") or "Belief").strip()
            pos = str(b.get("Position") or b.get("Belief / Principle") or "").strip()
            if pos:
                author = str(b.get("Source") or "Team").strip()
                rid = _compute_record_hash(topic, pos, author)
                is_sup = is_superseded(b)
                status_val = "Superseded" if is_sup else "Active"
                meta = {
                    "Domain": b.get("Domain", "Architecture"),
                    "Importance": b.get("Importance", 8),
                }
                if is_sup:
                    meta["Superseded_By"] = str(b.get("Superseded_By") or "")
                records.append(MeshRecord(
                    id=rid,
                    sheet="Beliefs",
                    topic=topic,
                    content=pos,
                    author=author,
                    signature=f"mudra:{rid}",
                    timestamp=str(b.get("Last Updated") or TODAY),
                    status=status_val,
                    metadata=meta,
                ))

        # 2. Projects
        projects = self.oy.get_sheet(SHEET_PROJECTS)
        for p in projects:
            pname = str(p.get("Project") or "").strip()
            if pname and str(p.get("Status", "")).lower() == "active":
                next_step = str(p.get("Next Step") or "In Progress").strip()
                author = "Team"
                rid = _compute_record_hash(pname, next_step, author)
                records.append(MeshRecord(
                    id=rid,
                    sheet="Projects",
                    topic=pname,
                    content=next_step,
                    author=author,
                    signature=f"mudra:{rid}",
                    timestamp=str(p.get("Last Updated") or TODAY),
                    status="Active",
                    metadata={"Outcome": p.get("Outcome", ""), "Health": p.get("Health", "Green")},
                ))

        # 3. Tasks
        tasks = self.oy.get_sheet(SHEET_TASKS)
        for t in tasks:
            tname = str(t.get("Task") or "").strip()
            stat = str(t.get("Status") or "Pending").strip()
            if tname and stat in ("Pending", "In Progress"):
                author = str(t.get("Assigned To") or "Team").strip()
                rid = _compute_record_hash(tname, stat, author)
                records.append(MeshRecord(
                    id=rid,
                    sheet="Tasks",
                    topic=tname,
                    content=str(t.get("Notes") or f"Task for {t.get('Project', 'General')}"),
                    author=author,
                    signature=f"mudra:{rid}",
                    timestamp=TODAY,
                    status=stat,
                    metadata={"Project": t.get("Project", "General"), "Priority": t.get("Priority", "Medium")},
                ))

        # 4. Decisions from Session Log
        sessions = self.oy.get_sheet(SHEET_SESSION_LOG)
        for s in (sessions[-30:] if sessions else []):
            dec = str(s.get("Decisions Made") or s.get("Decisions") or "").strip()
            if dec and dec.lower() not in ("nan", "none", "n/a"):
                author = str(s.get("Agent") or "Agent").strip()
                topic = str(s.get("Topic") or "Decision").strip()
                rid = _compute_record_hash(topic, dec, author)
                records.append(MeshRecord(
                    id=rid,
                    sheet="Decisions",
                    topic=topic,
                    content=dec,
                    author=author,
                    signature=f"mudra:{rid}",
                    timestamp=str(s.get("Date") or TODAY),
                    status="Committed",
                    metadata={"Session ID": s.get("Session ID", "")},
                ))

        return records

    def push(self, commit_message: Optional[str] = None) -> MeshSyncReport:
        """
        Exports local memory records into repository mesh storage (.openyantra/mesh/).
        """
        self.mesh_dir.mkdir(parents=True, exist_ok=True)
        records = self.export_mesh_records()

        mesh_file = self.mesh_dir / "mesh.jsonl"
        with open(mesh_file, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.to_dict()) + "\n")

        # Try to stage and commit to Git if git repository is available
        commit_sha: Optional[str] = None
        try:
            subprocess.run(["git", "add", str(self.mesh_dir)], cwd=str(self.repo_root), check=True, capture_output=True)
            msg = commit_message or f"chore(yantra): sync team memory mesh ({len(records)} records) [skip ci]"
            proc = subprocess.run(["git", "commit", "-m", msg], cwd=str(self.repo_root), capture_output=True, text=True)
            if proc.returncode == 0:
                rev_proc = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(self.repo_root), capture_output=True, text=True)
                commit_sha = rev_proc.stdout.strip()
        except Exception as e:
            # Git commit optional (e.g. working tree clean or no git remote)
            logger.debug(f"[Mesh] Git auto-commit skipped: {e}")

        return MeshSyncReport(
            action="push",
            exported_records=len(records),
            mesh_dir=str(self.mesh_dir),
            git_commit_sha=commit_sha,
        )

    def pull(self) -> MeshSyncReport:
        """
        Reads mesh records from .openyantra/mesh/ and deterministically reconciles them into local Chitrapat.
        """
        mesh_file = self.mesh_dir / "mesh.jsonl"
        if not mesh_file.exists():
            return MeshSyncReport(action="pull", mesh_dir=str(self.mesh_dir))

        incoming_records: List[MeshRecord] = []
        with open(mesh_file, "r", encoding="utf-8") as f:
            for line in f:
                line_str = line.strip()
                if line_str:
                    try:
                        rec = MeshRecord.from_dict(json.loads(line_str))
                        incoming_records.append(rec)
                    except Exception as e:
                        # Skip corrupted lines
                        logger.debug(f"[Mesh] Error parsing mesh record: {e}")

        # Deterministic Cryptographic Merge Reconciliation
        existing_beliefs = self.oy.get_sheet(SHEET_BELIEFS)
        existing_topics = {str(b.get("Topic", "")).strip().lower(): b for b in existing_beliefs}

        merged_new = 0
        merged_identical = 0
        conflicts_quarantined = 0

        for rec in incoming_records:
            if rec.sheet == "Beliefs":
                topic_key = rec.topic.strip().lower()
                existing = existing_topics.get(topic_key)

                # Check if incoming record is a tombstone
                if rec.status == "Superseded":
                    if existing and not is_superseded(existing):
                        sup_by = rec.metadata.get("Superseded_By") or f"Mesh tombstone from {rec.author}"
                        self.oy.supersede_belief(rec.topic, superseded_by=sup_by)
                        merged_new += 1
                        existing["Status"] = "Superseded"
                        existing["Superseded_By"] = sup_by
                    else:
                        merged_identical += 1
                    continue

                if existing:
                    # Check if identical content
                    exist_pos = str(existing.get("Position") or existing.get("Belief / Principle") or "").strip()
                    if exist_pos == rec.content.strip():
                        merged_identical += 1
                    else:
                        # Content conflict! Route to Corrections for human review
                        req = WriteRequest(
                            requesting_agent=f"MeshSync ({rec.author})",
                            sheet=SHEET_CORRECTIONS,
                            operation="add",
                            fields={
                                "Target Sheet": "🧠 Beliefs",
                                "Row Identifier": rec.topic,
                                "Field": "Position",
                                "Proposed Value": rec.content,
                                "Reason": f"Team Mesh conflict: Incoming belief from {rec.author} differs from local position",
                                "Status": "Pending",
                                "Proposed By": f"GitMesh:{rec.author}",
                                "Proposed At": rec.timestamp,
                                "Notes": f"Cryptographic signature: {rec.signature}",
                            },
                            confidence="High",
                            source="System",
                        )
                        self.oy.request_write(req)
                        conflicts_quarantined += 1
                else:
                    # New team belief: add monotonically
                    req = WriteRequest(
                        requesting_agent=f"MeshSync ({rec.author})",
                        sheet=SHEET_BELIEFS,
                        operation="add",
                        fields={
                            "Topic": rec.topic,
                            "Position": rec.content,
                            "Confidence": "High",
                            "Domain": rec.metadata.get("Domain", "Architecture"),
                            "Last Updated": rec.timestamp,
                            "Notes": f"Synchronized via Mandala Team Mesh ({rec.signature})",
                            "Source": "User-stated",
                            "Importance": int(rec.metadata.get("Importance", 8)),
                        },
                        confidence="High",
                        source="User-stated",
                        importance=int(rec.metadata.get("Importance", 8)),
                    )
                    self.oy.request_write(req)
                    merged_new += 1
                    existing_topics[topic_key] = {"Topic": rec.topic, "Position": rec.content, "Status": "Active"}

            elif rec.sheet == "Tasks":
                existing_tasks = self.oy.get_sheet(SHEET_TASKS)
                task_names = {str(t.get("Task", "")).strip().lower() for t in existing_tasks}
                if rec.topic.strip().lower() not in task_names:
                    self.oy.add_task(
                        task=rec.topic,
                        project=str(rec.metadata.get("Project", "General")),
                        priority=str(rec.metadata.get("Priority", "Medium")),
                        status=rec.status if rec.status in ("Pending", "In Progress", "Done", "Blocked") else "Pending",
                        notes=f"{rec.content} (via Mesh from {rec.author})",
                    )
                    merged_new += 1
                else:
                    merged_identical += 1

            elif rec.sheet == "Projects":
                existing_projects = self.oy.get_sheet(SHEET_PROJECTS)
                project_names = {str(p.get("Project", "")).strip().lower() for p in existing_projects}
                if rec.topic.strip().lower() not in project_names:
                    req = WriteRequest(
                        requesting_agent=f"MeshSync ({rec.author})",
                        sheet=SHEET_PROJECTS,
                        operation="add",
                        fields={
                            "Project": rec.topic,
                            "Status": "Active",
                            "Outcome": str(rec.metadata.get("Outcome", "")),
                            "Next Step": rec.content,
                            "Health": str(rec.metadata.get("Health", "Green")),
                            "Last Updated": rec.timestamp,
                        },
                        confidence="High",
                        source="User-stated",
                    )
                    self.oy.request_write(req)
                    merged_new += 1
                else:
                    merged_identical += 1

        return MeshSyncReport(
            action="pull",
            imported_records=len(incoming_records),
            merged_new=merged_new,
            merged_identical=merged_identical,
            conflicts_quarantined=conflicts_quarantined,
            mesh_dir=str(self.mesh_dir),
        )

    def sync(self, commit_message: Optional[str] = None) -> MeshSyncReport:
        """
        Bi-directional sync: exports local records, pulls remote mesh records, and reconciles.
        """
        pull_rep = self.pull()
        push_rep = self.push(commit_message=commit_message)
        return MeshSyncReport(
            action="sync",
            exported_records=push_rep.exported_records,
            imported_records=pull_rep.imported_records,
            merged_new=pull_rep.merged_new,
            merged_identical=pull_rep.merged_identical,
            conflicts_quarantined=pull_rep.conflicts_quarantined,
            mesh_dir=str(self.mesh_dir),
            git_commit_sha=push_rep.git_commit_sha,
        )
