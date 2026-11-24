import json
from pathlib import Path
import pytest

from openyantra.core import OpenYantra, SHEET_BELIEFS, is_superseded
from openyantra.yantra_mesh import GitMeshEngine, MeshRecord

def test_mesh_tombstone_export_and_pull_propagation(tmp_path):
    repo_a = tmp_path / "repo_a"
    repo_a.mkdir()
    ods_a = repo_a / "chitrapat.ods"
    oy_a = OpenYantra(ods_a)
    oy_a.bootstrap(user_name="Node A", occupation="Engineer")

    # Node A adds belief and then supersedes it
    oy_a.add_belief(topic="Database Engine", position="Use PostgreSQL 15", domain="Technical")
    oy_a.supersede_belief("Database Engine", superseded_by="Upgraded to SQLite WAL")

    # Export mesh records from Node A
    engine_a = GitMeshEngine(oy_a, repo_path=repo_a)
    records_a = engine_a.export_mesh_records()

    # Verify that superseded belief is exported as a tombstone record
    tombstone_rec = next((r for r in records_a if r.topic == "Database Engine" and r.sheet == "Beliefs"), None)
    assert tombstone_rec is not None, "Superseded belief must be exported as a tombstone"
    assert tombstone_rec.status == "Superseded", "Tombstone record status must be 'Superseded'"
    assert tombstone_rec.metadata.get("Superseded_By") == "Upgraded to SQLite WAL"

    # Push to Node A's mesh file
    push_report = engine_a.push()
    assert push_report.exported_records >= 1

    # Node B starts with the active belief
    repo_b = tmp_path / "repo_b"
    repo_b.mkdir()
    ods_b = repo_b / "chitrapat.ods"
    oy_b = OpenYantra(ods_b)
    oy_b.bootstrap(user_name="Node B", occupation="Engineer")
    oy_b.add_belief(topic="Database Engine", position="Use PostgreSQL 15", domain="Technical")

    # Verify Node B belief is active initially
    beliefs_b_initial = oy_b.get_sheet(SHEET_BELIEFS)
    b_initial = next((b for b in beliefs_b_initial if b.get("Topic") == "Database Engine"), None)
    assert b_initial is not None
    assert not is_superseded(b_initial)

    # Sync Node A's mesh into Node B's mesh directory
    mesh_dir_b = repo_b / ".openyantra" / "mesh"
    mesh_dir_b.mkdir(parents=True)
    mesh_file_a = repo_a / ".openyantra" / "mesh" / "mesh.jsonl"
    (mesh_dir_b / "mesh.jsonl").write_text(mesh_file_a.read_text(encoding="utf-8"), encoding="utf-8")

    # Node B pulls from mesh
    engine_b = GitMeshEngine(oy_b, repo_path=repo_b)
    pull_report = engine_b.pull()
    assert pull_report.imported_records >= 1

    # Verify that Node B's belief is now marked Superseded
    beliefs_b_after = oy_b.get_sheet(SHEET_BELIEFS)
    b_after = next((b for b in beliefs_b_after if b.get("Topic") == "Database Engine"), None)
    assert b_after is not None
    assert is_superseded(b_after), "Belief on Node B must be superseded after pulling tombstone"
