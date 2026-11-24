"""
tests/test_mesh.py -- Unit and Integration tests for Team Memory Mesh & Soul Matrix (Mandala)
OpenYantra v7.1.0 ("Mandala")
"""

import json

import pytest

import openyantra.cli as cli
from openyantra.core import (
    SHEET_BELIEFS,
    SHEET_CORRECTIONS,
    SHEET_PROJECTS,
    SHEET_SESSION_LOG,
    SHEET_TASKS,
    TODAY,
    OpenYantra,
    WriteRequest,
)
from openyantra.yantra_mesh import (
    DEFAULT_SOUL_ROLES,
    GitMeshEngine,
    MeshRecord,
    SoulMatrix,
    _compute_record_hash,
)

# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_team_vault(tmp_path):
    """Sets up an initialized OpenYantra Chitrapat for mesh testing."""
    ods_path = tmp_path / "chitrapat.ods"
    oy = OpenYantra(ods_path)
    oy.bootstrap(user_name="Mandala Dev", occupation="Distributed Systems Engineer")

    # 1. Active Beliefs
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_BELIEFS,
        "add",
        fields={
            "Topic": "Offline-First Invariant",
            "Position": "Never depend on remote cloud APIs for core memory durability",
            "Confidence": "High",
            "Domain": "Architecture",
            "Last Updated": TODAY,
            "Source": "User-stated",
            "Importance": 9,
        },
        confidence="High",
        source="User-stated",
        importance=9,
    ))

    # 2. Active Projects
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_PROJECTS,
        "add",
        fields={
            "Project": "OpenYantra Mandala",
            "Status": "Active",
            "Outcome": "Release Git-native team memory mesh",
            "Next Step": "Implement Soul Matrix partitioning",
            "Health": "Green",
            "Last Updated": TODAY,
        },
        confidence="High",
        source="User-stated",
    ))

    # 3. Tasks tagged for subagents
    oy.add_task(
        task="Write regression test suite @tester",
        project="OpenYantra Mandala",
        priority="High",
        status="Pending",
        notes="Mandatory coverage for mesh sync @tester",
    )
    oy.add_task(
        task="Refactor SQLite mutex lock @coder",
        project="OpenYantra Mandala",
        priority="Medium",
        status="Pending",
        notes="Improve multi-threaded read concurrency @coder",
    )

    # 4. Open Loops tagged for subagents
    oy.open_loop(
        topic="Benchmark lock latency @coder",
        context="Evaluate wal2 vs memory-mapped I/O @coder",
        priority="Medium",
    )

    # 5. Session Log Decisions
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_SESSION_LOG,
        "add",
        fields={
            "Date": TODAY,
            "Agent": "Claude-Code",
            "Topic": "Storage Format",
            "Decisions Made": "Adopt jsonl for portable mesh storage",
            "Notes": "Git-friendly line-delimited records",
            "Session ID": "sess-mandala-001",
        },
        confidence="High",
        source="User-stated",
    ))

    return oy


# ── Unit Tests: MeshRecord & Hashing ─────────────────────────────────────────

def test_mesh_record_serialization():
    rec = MeshRecord(
        id="hash-1234",
        sheet="Beliefs",
        topic="Local First",
        content="Always store locally",
        author="Dev1",
        signature="mudra:hash-1234",
        timestamp=TODAY,
        status="Active",
        metadata={"Importance": 9},
    )
    data = rec.to_dict()
    assert data["id"] == "hash-1234"
    assert data["topic"] == "Local First"

    rec2 = MeshRecord.from_dict(data)
    assert rec2.id == rec.id
    assert rec2.content == rec.content
    assert rec2.metadata == {"Importance": 9}


def test_compute_record_hash_deterministic():
    h1 = _compute_record_hash("SQLite WAL", "Always use WAL mode", "Architect")
    h2 = _compute_record_hash(" sqlite wal ", "always use wal mode ", "architect")
    assert h1 == h2
    assert len(h1) == 16


# ── Unit Tests: SoulMatrix (Namespace Partitioning) ──────────────────────────

def test_soul_matrix_roles_and_switching(tmp_path):
    matrix = SoulMatrix(repo_root=tmp_path)
    assert matrix.get_active_role() == "architect"

    # Switch to coder
    res = matrix.set_active_role("coder")
    assert res["status"] == "success"
    assert res["active_role"] == "coder"
    assert matrix.get_active_role() == "coder"

    # Switch with leading '@' symbol and whitespace
    res2 = matrix.set_active_role("  @security  ")
    assert res2["active_role"] == "security"
    assert matrix.get_active_role() == "security"

    # Fallback on unknown role
    res3 = matrix.set_active_role("unknown-alien-role")
    assert res3["active_role"] == "architect"


def test_soul_matrix_role_context_filtering(mock_team_vault, tmp_path):
    matrix = SoulMatrix(repo_root=tmp_path)

    # Context for @coder
    coder_ctx = matrix.get_role_context(mock_team_vault, "coder")
    assert coder_ctx["role"] == "coder"
    assert coder_ctx["tag"] == "@coder"
    assert len(coder_ctx["active_tasks"]) == 1
    assert "Refactor SQLite mutex lock" in coder_ctx["active_tasks"][0]["Task"]
    assert len(coder_ctx["open_loops"]) == 1
    assert "Benchmark lock latency" in coder_ctx["open_loops"][0]["Topic"]

    # Context for @tester
    tester_ctx = matrix.get_role_context(mock_team_vault, "tester")
    assert tester_ctx["role"] == "tester"
    assert len(tester_ctx["active_tasks"]) == 1
    assert "Write regression test suite" in tester_ctx["active_tasks"][0]["Task"]
    assert len(tester_ctx["open_loops"]) == 0

    # Role listing with metrics
    roles = matrix.list_roles(mock_team_vault)
    assert len(roles) == len(DEFAULT_SOUL_ROLES)
    coder_role = next(r for r in roles if r["name"] == "coder")
    assert coder_role["tasks_count"] == 1
    assert coder_role["open_loops_count"] == 1


# ── Integration Tests: GitMeshEngine Push & Pull ─────────────────────────────

def test_git_mesh_export_records(mock_team_vault, tmp_path):
    engine = GitMeshEngine(mock_team_vault, repo_path=tmp_path)
    records = engine.export_mesh_records()

    sheets = {r.sheet for r in records}
    assert "Beliefs" in sheets
    assert "Projects" in sheets
    assert "Tasks" in sheets
    assert "Decisions" in sheets

    belief_rec = next(r for r in records if r.sheet == "Beliefs")
    assert belief_rec.topic == "Offline-First Invariant"
    assert "remote cloud APIs" in belief_rec.content
    assert belief_rec.signature.startswith("mudra:")


def test_git_mesh_push_and_pull_monotonic_merge(mock_team_vault, tmp_path):
    repo_a = tmp_path / "repo_a"
    repo_a.mkdir()
    engine_a = GitMeshEngine(mock_team_vault, repo_path=repo_a)

    # 1. Push from Vault A
    push_report = engine_a.push()
    assert push_report.action == "push"
    assert push_report.exported_records >= 4

    mesh_file = repo_a / ".openyantra" / "mesh" / "mesh.jsonl"
    assert mesh_file.exists()

    # 2. Setup fresh Vault B
    repo_b = tmp_path / "repo_b"
    repo_b.mkdir()
    mesh_dir_b = repo_b / ".openyantra" / "mesh"
    mesh_dir_b.mkdir(parents=True)
    (mesh_dir_b / "mesh.jsonl").write_text(mesh_file.read_text(encoding="utf-8"), encoding="utf-8")

    ods_b = repo_b / "chitrapat.ods"
    oy_b = OpenYantra(ods_b)
    oy_b.bootstrap(user_name="Peer Dev", occupation="Engineer")

    engine_b = GitMeshEngine(oy_b, repo_path=repo_b)

    # 3. Pull into Vault B
    pull_report = engine_b.pull()
    assert pull_report.action == "pull"
    assert pull_report.imported_records >= 4
    assert pull_report.merged_new >= 1
    assert pull_report.conflicts_quarantined == 0

    # Verify belief was imported
    beliefs_b = oy_b.get_sheet(SHEET_BELIEFS)
    topics_b = [b.get("Topic") for b in beliefs_b]
    assert "Offline-First Invariant" in topics_b

    # Verify task was imported
    tasks_b = oy_b.get_sheet(SHEET_TASKS)
    task_names_b = [t.get("Task") for t in tasks_b]
    assert any("Write regression test suite" in t for t in task_names_b)

    # 4. Re-pulling identical records should be idempotent
    pull_report_2 = engine_b.pull()
    assert pull_report_2.merged_new == 0
    assert pull_report_2.merged_identical >= 1


def test_git_mesh_conflict_routing_to_corrections(mock_team_vault, tmp_path):
    repo_dir = tmp_path / "mesh_repo"
    mesh_dir = repo_dir / ".openyantra" / "mesh"
    mesh_dir.mkdir(parents=True)

    # Create a conflicting remote belief record for "Offline-First Invariant"
    conflicting_record = MeshRecord(
        id="conflict-hash-999",
        sheet="Beliefs",
        topic="Offline-First Invariant",
        content="All state MUST be stored exclusively in AWS Cloud DynamoDB",
        author="RemoteCloudArchitect",
        signature="mudra:conflict-hash-999",
        timestamp=TODAY,
        status="Active",
        metadata={"Domain": "Architecture", "Importance": 10},
    )

    mesh_file = mesh_dir / "mesh.jsonl"
    mesh_file.write_text(json.dumps(conflicting_record.to_dict()) + "\n", encoding="utf-8")

    engine = GitMeshEngine(mock_team_vault, repo_path=repo_dir)
    pull_report = engine.pull()

    # Conflict must be quarantined
    assert pull_report.conflicts_quarantined == 1

    # Original belief in SHEET_BELIEFS remains untouched
    beliefs = mock_team_vault.get_sheet(SHEET_BELIEFS)
    orig_belief = next(b for b in beliefs if b.get("Topic") == "Offline-First Invariant")
    assert "Never depend on remote cloud APIs" in orig_belief.get("Position")

    # Conflict routed to SHEET_CORRECTIONS with status Pending
    corrections = mock_team_vault.get_sheet(SHEET_CORRECTIONS)
    pending_corrections = [c for c in corrections if c.get("Status") == "Pending"]
    assert len(pending_corrections) >= 1
    matched = next(c for c in pending_corrections if c.get("Row Identifier") == "Offline-First Invariant")
    assert matched["Proposed Value"] == "All state MUST be stored exclusively in AWS Cloud DynamoDB"
    assert "RemoteCloudArchitect" in matched["Proposed By"]


def test_git_mesh_sync_bidirectional(mock_team_vault, tmp_path):
    engine = GitMeshEngine(mock_team_vault, repo_path=tmp_path)
    sync_report = engine.sync(commit_message="test sync pass")
    assert sync_report.action == "sync"
    assert sync_report.exported_records >= 4
    assert sync_report.imported_records >= 0


# ── CLI End-to-End Tests ─────────────────────────────────────────────────────

def test_cli_soul_commands(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    # 1. soul --list --json
    monkeypatch.setattr("sys.argv", ["yantra", "soul", "--list", "--json"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
    captured = capsys.readouterr()
    json_lines = [
        line for line in captured.out.splitlines()
        if not line.startswith("[VidyaKosha]") and not line.startswith("[OpenYantra]")
    ]
    roles = json.loads("\n".join(json_lines).strip())
    assert len(roles) == 5

    # 2. soul --switch coder
    monkeypatch.setattr("sys.argv", ["yantra", "soul", "--switch", "coder"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0

    # 3. soul --current
    monkeypatch.setattr("sys.argv", ["yantra", "soul", "--current"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert "@coder" in captured.out


def test_cli_mesh_push_and_pull(mock_team_vault, monkeypatch, capsys):
    vault_path = str(mock_team_vault.path)

    # 1. yantra mesh push --json
    monkeypatch.setattr("sys.argv", ["yantra", "--file", vault_path, "mesh", "push", "--json"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
    captured = capsys.readouterr()
    push_lines = [
        line for line in captured.out.splitlines()
        if not line.startswith("[VidyaKosha]") and not line.startswith("[OpenYantra]")
    ]
    push_data = json.loads("\n".join(push_lines).strip())
    assert push_data["action"] == "push"
    assert push_data["exported_records"] >= 4

    # 2. yantra mesh pull --json
    monkeypatch.setattr("sys.argv", ["yantra", "--file", vault_path, "mesh", "pull", "--json"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
    captured = capsys.readouterr()
    pull_lines = [
        line for line in captured.out.splitlines()
        if not line.startswith("[VidyaKosha]") and not line.startswith("[OpenYantra]")
    ]
    pull_data = json.loads("\n".join(pull_lines).strip())
    assert pull_data["action"] == "pull"
    assert pull_data["imported_records"] >= 4
