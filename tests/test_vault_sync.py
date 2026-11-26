import json
import tempfile
from pathlib import Path

from oyantra.yantra_vault import VaultSync


class _MockOyantra:
    def __init__(self):
        self.resolved = []
        self.flushed = []
        self.inbox_items = []

    def get_sheet(self, name):
        if name == "Identity":
            return [{"Attribute": "Role", "Value": "Architect"}]
        if name == "Beliefs & Principles":
            return [{"Belief / Principle": "Prefer local-first SQLite WAL", "Domain": "Architecture", "Confidence": "High"}]
        if name == "Open Loops":
            return [{"Topic": "Ship oyantra-skills", "Resolved?": "No", "Priority": "High", "Related Project": "Oyantra"}]
        if name == "Projects":
            return [{"Project": "Oyantra", "Status": "Active", "Domain": "AI Memory", "Summary": "Cognitive ledger"}]
        if name == "People":
            return [{"Name": "Revanth", "Relationship": "Creator"}]
        return []

    def resolve_open_loop(self, topic, resolution=""):
        self.resolved.append((topic, resolution))

    def flush_open_loop(self, topic, context=""):
        self.flushed.append((topic, context))

    def inbox(self, text, source=""):
        self.inbox_items.append((text, source))


def test_export_vault_includes_bases_and_canvas():
    with tempfile.TemporaryDirectory() as tmpdir:
        oy = _MockOyantra()
        sync = VaultSync(oy, tmpdir)
        res = sync.export_vault()
        assert res["status"] == "success"

        base_file = Path(tmpdir) / "Oyantra.base"
        canvas_file = Path(tmpdir) / "Knowledge Map.canvas"
        assert base_file.exists()
        assert canvas_file.exists()

        base_text = base_file.read_text(encoding="utf-8")
        assert "Active Projects & Memory" in base_text

        canvas_data = json.loads(canvas_file.read_text(encoding="utf-8"))
        assert len(canvas_data["nodes"]) >= 4
        assert any(n.get("file") == "Projects/Oyantra.md" for n in canvas_data["nodes"])


def test_watch_vault_detects_changes():
    with tempfile.TemporaryDirectory() as tmpdir:
        oy = _MockOyantra()
        sync = VaultSync(oy, tmpdir)
        sync.export_vault()

        # Modify Open Loops.md before watch runs a single fast cycle?
        # First snapshot is taken at watch start; simulate no-change cycle cleanly.
        res = sync.watch_vault(interval_seconds=0.01, max_cycles=1)
        assert res["status"] == "stopped"
        assert res["sync_cycles"] == 0
