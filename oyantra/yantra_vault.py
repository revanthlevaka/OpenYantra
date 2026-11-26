"""
yantra_vault.py -- Bi-Directional Obsidian Markdown Vault Synchronizer v6.0
Exports Oyantra memory sheets into an elegant Obsidian vault with YAML frontmatter,
wikilinks, and task checklists; parses changes made in Obsidian and syncs them back.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import logging as _oy_logging
_oy_log = _oy_logging.getLogger("oyantra")


class VaultSync:
    """
    Manages bi-directional synchronization between Oyantra (Chitrapat) and an Obsidian Vault.
    """

    def __init__(self, oy: Any, vault_dir: str | Path):
        self.oy = oy
        self.vault_dir = self._checked_dir(vault_dir)

    def _p(self, *parts: str) -> Path:
        """Join parts under the vault and refuse anything that escapes it."""
        base = os.path.normpath(str(self.vault_dir))
        full = os.path.normpath(os.path.join(base, *parts))
        if full != base and not full.startswith(base + os.sep):
            raise ValueError("path escapes the vault directory")
        return Path(full)

    @staticmethod
    def _checked_dir(vault_dir: str | Path) -> Path:
        """Resolve the vault path and keep it inside an allowed root.

        Allowed roots: the user's home, the system temp dir, and any path listed
        in OYANTRA_VAULT_ROOT (os.pathsep separated). Stops a request from
        pointing the vault at system or other users' directories.
        """
        target = os.path.realpath(os.path.expanduser(str(vault_dir)))
        roots = [os.path.realpath(os.path.expanduser("~")),
                 os.path.realpath(tempfile.gettempdir())]
        for extra in os.environ.get("OYANTRA_VAULT_ROOT", "").split(os.pathsep):
            if extra.strip():
                roots.append(os.path.realpath(os.path.expanduser(extra)))
        for root in roots:
            if target == root or target.startswith(root.rstrip(os.sep) + os.sep):
                return Path(target)
        raise ValueError("vault path must be inside your home directory "
                         "(or a root listed in OYANTRA_VAULT_ROOT)")

    def export_vault(self) -> Dict[str, Any]:
        """
        Exports all key knowledge domains into structured Markdown files with YAML frontmatter.
        """
        self._p().mkdir(parents=True, exist_ok=True)
        self._p("Projects").mkdir(exist_ok=True)
        self._p("People").mkdir(exist_ok=True)
        self._p("Sessions").mkdir(exist_ok=True)

        exported_files = []

        # 1. Identity.md
        identity_rows = self.oy.get_sheet("Identity")
        id_lines = ["---", "type: identity", f"exported_at: {datetime.now(timezone.utc).isoformat()}", "---", "# Identity & Core Persona\n"]
        for row in identity_rows:
            attr = row.get("Attribute") or row.get("Key") or ""
            val = row.get("Value") or ""
            if attr:
                id_lines.append(f"- **{attr}**: {val}")
        id_path = self._p("Identity.md")
        with open(id_path, "w", encoding="utf-8") as f:
            f.write("\n".join(id_lines) + "\n")
        exported_files.append(str(id_path))

        # 2. Beliefs.md
        beliefs_rows = self.oy.get_sheet("Beliefs & Principles")
        b_lines = ["---", "type: beliefs", f"exported_at: {datetime.now(timezone.utc).isoformat()}", "---", "# Beliefs & Principles\n"]
        for b in beliefs_rows:
            stmt = b.get("Belief / Principle") or ""
            if not stmt or str(stmt).lower() == "nan":
                continue
            domain = b.get("Domain", "General")
            conf = b.get("Confidence", "High")
            notes = b.get("Notes", "")
            b_lines.append(f"### {stmt}")
            b_lines.append(f"- **Domain**: {domain} | **Confidence**: {conf}")
            if notes and str(notes).lower() != "nan":
                b_lines.append(f"- *Notes*: {notes}")
            b_lines.append("")
        b_path = self._p("Beliefs.md")
        with open(b_path, "w", encoding="utf-8") as f:
            f.write("\n".join(b_lines) + "\n")
        exported_files.append(str(b_path))

        # 3. Open Loops.md
        loops_rows = self.oy.get_sheet("Open Loops")
        l_lines = ["---", "type: open_loops", f"exported_at: {datetime.now(timezone.utc).isoformat()}", "---", "# Open Loops & Pending Queries\n"]
        l_lines.append("> Check off any item (`- [x]`) in Obsidian and run `yantra vault import` to resolve it automatically.\n")
        for loop in loops_rows:
            topic = str(loop.get("Topic", "")).strip()
            if not topic or topic.lower() == "nan":
                continue
            is_resolved = str(loop.get("Resolved?", "")).strip().lower() in ("yes", "true")
            mark = "x" if is_resolved else " "
            prio = loop.get("Priority", "Medium")
            ctx = loop.get("Context / What's Unresolved", "")
            proj = loop.get("Related Project", "")
            proj_link = f" [[Projects/{proj}]]" if proj and str(proj).lower() != "nan" else ""
            l_lines.append(f"- [{mark}] **{topic}** (Priority: {prio}){proj_link}")
            if ctx and str(ctx).lower() != "nan":
                l_lines.append(f"  - Context: {ctx}")
        l_path = self._p("Open Loops.md")
        with open(l_path, "w", encoding="utf-8") as f:
            f.write("\n".join(l_lines) + "\n")
        exported_files.append(str(l_path))

        # 4. Projects/*.md
        proj_rows = self.oy.get_sheet("Projects")
        for proj in proj_rows:
            name = str(proj.get("Project", "")).strip()
            if not name or name.lower() == "nan":
                continue
            safe_name = re.sub(r'[\/:*?"<>|]', "_", name)
            status = proj.get("Status", "Active")
            domain = proj.get("Domain", "")
            summary = proj.get("Summary", "")
            p_lines = [
                "---",
                "type: project",
                f"project: \"{name}\"",
                f"status: \"{status}\"",
                f"domain: \"{domain}\"",
                "---",
                f"# Project: {name}\n",
                f"**Status**: `{status}` | **Domain**: {domain}\n",
                f"## Overview\n{summary}\n" if summary else "",
                "## Related Notes\n- See also: [[Open Loops]], [[Identity]]\n"
            ]
            proj_file = self._p("Projects", f"{safe_name}.md")
            with open(proj_file, "w", encoding="utf-8") as f:
                f.write("\n".join(p_lines) + "\n")
            exported_files.append(str(proj_file))

        # 5. People/*.md
        people_rows = self.oy.get_sheet("People")
        for p in people_rows:
            name = str(p.get("Name", "")).strip()
            if not name or name.lower() == "nan":
                continue
            safe_name = re.sub(r'[\/:*?"<>|]', "_", name)
            rel = p.get("Relationship", "")
            ctx = p.get("Context", "")
            notes = p.get("Notes", "")
            p_lines = [
                "---",
                "type: person",
                f"name: \"{name}\"",
                f"relationship: \"{rel}\"",
                "---",
                f"# Person: {name}\n",
                f"**Relationship**: {rel}\n",
                f"## Context\n{ctx}\n" if ctx else "",
                f"## Notes\n{notes}\n" if notes else ""
            ]
            person_file = self._p("People", f"{safe_name}.md")
            with open(person_file, "w", encoding="utf-8") as f:
                f.write("\n".join(p_lines) + "\n")
            exported_files.append(str(person_file))

        # 6. Oyantra.base (Obsidian Bases view)
        base_lines = [
            "filters:",
            "  or:",
            "    - 'type == \"project\"'",
            "    - 'type == \"open_loops\"'",
            "    - 'type == \"beliefs\"'",
            "views:",
            "  - type: table",
            "    name: Active Projects & Memory",
            "    order:",
            "      - file.name",
            "      - type",
            "      - status",
            "      - domain",
        ]
        base_file = self._p("Oyantra.base")
        with open(base_file, "w", encoding="utf-8") as f:
            f.write("\n".join(base_lines) + "\n")
        exported_files.append(str(base_file))

        # 7. Knowledge Map.canvas (JSON Canvas 1.0)
        nodes = [
            {"id": "oy-id", "type": "file", "file": "Identity.md", "x": 0, "y": 0, "width": 260, "height": 120},
            {"id": "oy-bel", "type": "file", "file": "Beliefs.md", "x": -340, "y": 180, "width": 260, "height": 120},
            {"id": "oy-loops", "type": "file", "file": "Open Loops.md", "x": 340, "y": 180, "width": 260, "height": 120},
        ]
        edges = [
            {"id": "e-id-bel", "fromNode": "oy-id", "toNode": "oy-bel"},
            {"id": "e-id-loops", "fromNode": "oy-id", "toNode": "oy-loops"},
        ]
        for idx, proj in enumerate(proj_rows[:12]):
            pname = str(proj.get("Project", "")).strip()
            if not pname or pname.lower() == "nan":
                continue
            safe_name = re.sub(r'[\/:*?"<>|]', "_", pname)
            nid = f"oy-proj-{idx}"
            nodes.append({
                "id": nid,
                "type": "file",
                "file": f"Projects/{safe_name}.md",
                "x": (idx % 3 - 1) * 300,
                "y": 360 + (idx // 3) * 160,
                "width": 250,
                "height": 110,
            })
            edges.append({"id": f"e-id-{nid}", "fromNode": "oy-id", "toNode": nid})

        canvas_file = self._p("Knowledge Map.canvas")
        with open(canvas_file, "w", encoding="utf-8") as f:
            json.dump({"nodes": nodes, "edges": edges}, f, indent=2)
        exported_files.append(str(canvas_file))

        return {
            "status": "success",
            "vault_dir": str(self.vault_dir),
            "files_exported": len(exported_files)
        }

    def import_vault(self) -> Dict[str, Any]:
        """
        Parses modified Markdown files in the Obsidian vault and syncs updates back to Oyantra.
        Specifically handles:
        - Resolving checked open loops (`- [x] **Topic**`)
        - Ingesting newly added unchecked open loops (`- [ ] New loop`)
        """
        if not self._p().exists():
            return {"status": "error", "message": f"Vault dir {self.vault_dir} not found"}

        loops_resolved = []
        new_loops_created = []

        # 1. Parse Open Loops.md
        loops_path = self._p("Open Loops.md")
        if loops_path.exists():
            with open(loops_path, "r", encoding="utf-8") as f:
                content = f.read()

            existing_loops = self.oy.get_sheet("Open Loops")
            loop_map = {
                str(l.get("Topic", "")).strip().lower(): l
                for l in existing_loops if l.get("Topic")
            }

            # Find all checklist items: - [x] **Topic** or - [ ] Topic
            pattern = re.compile(r"^\s*-\s*\[([ xX])\]\s+(?:\*\*(.*?)\*\*|(.*?))(?:\s+\(Priority:.*?\))?(?:\s+\[\[.*?\]\])?\s*$", re.MULTILINE)
            for match in pattern.finditer(content):
                checked = match.group(1).lower() == "x"
                topic = (match.group(2) or match.group(3) or "").strip()
                if not topic or topic.lower() == "nan":
                    continue

                topic_key = topic.lower()
                if topic_key in loop_map:
                    sheet_resolved = str(loop_map[topic_key].get("Resolved?", "")).strip().lower() in ("yes", "true")
                    if checked and not sheet_resolved:
                        # User checked it off in Obsidian -> resolve in Oyantra
                        try:
                            self.oy.resolve_open_loop(topic, resolution="Checked off in Obsidian Vault")
                            loops_resolved.append(topic)
                        except Exception:
                            _oy_log.debug("ignored error", exc_info=True)
                elif not checked:
                    # New unchecked item added by user in Obsidian
                    try:
                        self.oy.flush_open_loop(topic=topic, context="Imported from Obsidian Vault Open Loops.md")
                        new_loops_created.append(topic)
                    except Exception:
                        _oy_log.debug("ignored error", exc_info=True)

        # 2. Check for an optional Inbox.md in the vault
        inbox_imported = []
        inbox_path = self._p("Inbox.md")
        if inbox_path.exists():
            with open(inbox_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line in lines:
                clean_line = line.strip().lstrip("-* ").strip()
                if clean_line and not clean_line.startswith("#") and not clean_line.startswith("---"):
                    try:
                        self.oy.inbox(clean_line, source="User-stated")
                        inbox_imported.append(clean_line)
                    except Exception:
                        _oy_log.debug("ignored error", exc_info=True)


        return {
            "status": "success",
            "vault_dir": str(self.vault_dir),
            "loops_resolved": loops_resolved,
            "new_loops_created": new_loops_created,
            "inbox_items_imported": inbox_imported
        }

    def _snapshot_mtimes(self) -> Dict[str, float]:
        """Collect modification times for watched Markdown files in the vault."""
        watched = {}
        for rel in ("Open Loops.md", "Inbox.md"):
            p = self._p(rel)
            if p.exists():
                watched[rel] = p.stat().st_mtime
        return watched

    def watch_vault(self, interval_seconds: float = 2.0, max_cycles: Optional[int] = None) -> Dict[str, Any]:
        """
        Watch the Obsidian vault for edits made by the user or Obsidian connectors
        and automatically import resolved loops and Inbox.md notes.
        """
        if not self._p().exists():
            return {"status": "error", "message": f"Vault dir {self.vault_dir} not found"}

        last_mtimes = self._snapshot_mtimes()
        sync_count = 0
        cycles = 0

        try:
            while max_cycles is None or cycles < max_cycles:
                time.sleep(interval_seconds)
                cycles += 1
                current = self._snapshot_mtimes()
                if current != last_mtimes:
                    self.import_vault()
                    last_mtimes = current
                    sync_count += 1
        except KeyboardInterrupt:
            pass

        return {
            "status": "stopped",
            "vault_dir": str(self.vault_dir),
            "sync_cycles": sync_count,
        }
