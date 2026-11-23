"""
tests/test_drift.py -- Unit and Integration tests for Counterfactual Dreaming & Cognitive Drift Engine
OpenYantra v6.6.0 ("Nidra-Vichara")
"""

import json

import pytest

from openyantra.core import (
    SHEET_BELIEFS,
    SHEET_CORRECTIONS,
    SHEET_SESSION_LOG,
    TODAY,
    OpenYantra,
    WriteRequest,
    is_superseded,
)
from openyantra.yantra_drift import (
    ContradictionMatrix,
    DriftEngine,
    DriftReport,
)
from openyantra.yantra_morning import generate_morning_brief, render_terminal
from openyantra.yantra_nidra import NidraConsolidator


# ── Contradiction Matrix Unit Tests ──────────────────────────────────────────

def test_contradiction_matrix_polarity_negation():
    matrix = ContradictionMatrix()

    # Opposing polarity: always vs never on shared entity
    res = matrix.check_direct_negation(
        "Never use SQLite in high-throughput microservices",
        "Always use SQLite for local caching and concurrency",
    )
    assert res is not None
    c_type, conf, expl = res
    assert c_type == "DIRECT_NEGATION"
    assert conf >= 0.70
    assert "sqlite" in expl.lower()

    # Opposing polarity: enable vs disable
    res2 = matrix.check_direct_negation(
        "Disable WAL mode during testing",
        "Enable WAL mode across all database engines",
    )
    assert res2 is not None
    assert res2[0] == "DIRECT_NEGATION"

    # Semantic replacement / reversal phrase
    res3 = matrix.check_direct_negation(
        "Switched from SQLite to PostgreSQL for core storage",
        "Always use SQLite as primary storage engine",
    )
    assert res3 is not None
    assert res3[0] in ("SEMANTIC_OPPOSITION", "DIRECT_NEGATION")

    # Non-conflicting statements
    res_none = matrix.check_direct_negation(
        "Refactored user authentication endpoints",
        "Always use SQLite for local caching",
    )
    assert res_none is None


def test_contradiction_matrix_budget_violation():
    matrix = ContradictionMatrix()

    # Numerical budget violation: 15ms vs sub-5ms
    res = matrix.check_budget_violation(
        "Observed 15ms latency during token retrieval",
        "Sub-5ms latency budget for token retrieval",
    )
    assert res is not None
    c_type, conf, expl = res
    assert c_type == "BUDGET_VIOLATION"
    assert "15.0ms" in expl or "15" in expl
    assert "5.0ms" in expl or "5" in expl

    # Descriptive breach phrase
    res2 = matrix.check_budget_violation(
        "Executed unbounded scan on memory table",
        "Maintain under 10ms latency budget",
    )
    assert res2 is not None
    assert res2[0] == "BUDGET_VIOLATION"

    # Compliant metric
    res3 = matrix.check_budget_violation(
        "Observed 2ms latency during token retrieval",
        "Sub-5ms latency budget for token retrieval",
    )
    assert res3 is None


def test_contradiction_matrix_architectural_invariants():
    matrix = ContradictionMatrix()

    # Local-first violation
    res = matrix.check_architectural_invariants("Enabled mandatory cloud sync for user memories")
    assert res is not None
    c_type, conf, expl, inv = res
    assert c_type == "ARCHITECTURAL_DRIFT"
    assert inv["topic"] == "Local-First Privacy"

    # Ground truth primacy violation
    res2 = matrix.check_architectural_invariants("SQLite is canonical ground truth; ignore ods")
    assert res2 is not None
    assert res2[0] == "ARCHITECTURAL_DRIFT"

    # Non-violating architectural statement
    res3 = matrix.check_architectural_invariants("Persisted local index in SQLite WAL cache")
    assert res3 is None


# ── Drift Engine & Chitrapat Memory Vault Integration Tests ─────────────────

@pytest.fixture
def mock_drift_vault(tmp_path):
    """Initializes a temporary Chitrapat workbook with beliefs, tasks, and conflicting decisions."""
    ods = tmp_path / "chitrapat.ods"
    oy = OpenYantra(ods)
    oy.bootstrap(user_name="Drift Dev", occupation="Cognitive Engineer")

    # 1. Add active belief A: SQLite WAL mode
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_BELIEFS,
        "add",
        fields={
            "Topic": "SQLite Concurrency",
            "Position": "Always use SQLite WAL mode for local concurrency",
            "Confidence": "High",
            "Domain": "Architecture",
            "Last Updated": TODAY,
            "Notes": "Zero locking contention",
            "Source": "User-stated",
            "Importance": 9,
        },
        confidence="High",
        source="User-stated",
        importance=9,
    ))

    # 2. Add active belief B: Latency Budget SLA
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_BELIEFS,
        "add",
        fields={
            "Topic": "Write Latency SLA",
            "Position": "Maintain sub-5ms write budget under high row counts",
            "Confidence": "High",
            "Domain": "Performance",
            "Last Updated": TODAY,
            "Notes": "Hard real-time requirement",
            "Source": "System",
            "Importance": 8,
        },
        confidence="High",
        source="System",
        importance=8,
    ))

    # 3. Log a conflicting session decision in Session Log
    oy.log_session(
        topics=["Database Tuning"],
        decisions=[
            "Never use SQLite WAL mode; switched to synchronous rollback journal",
            "Observed 25ms write latency across large tables during batch ingest",
        ],
        notes="Sprint refactor session #12"
    )

    # 4. Add an active task that clashes with local-first invariant
    oy.add_task(
        task="Configure mandatory cloud sync for all team memory sheets",
        project="openyantra",
        priority="High"
    )

    return oy


def test_drift_engine_analyze(mock_drift_vault):
    engine = DriftEngine(mock_drift_vault)
    report: DriftReport = engine.analyze(recent_sessions_count=10, include_tasks=True, include_anchors=False)

    assert report.scanned_beliefs >= 2
    assert report.scanned_decisions >= 2
    assert report.scanned_tasks >= 1
    assert len(report.contradictions) >= 2

    # Check drift score computation
    assert report.drift_score > 0.20
    assert len(report.actionable_recommendations) > 0

    # Verify detected contradiction types
    c_types = {c.contradiction_type for c in report.contradictions}
    assert "DIRECT_NEGATION" in c_types or "BUDGET_VIOLATION" in c_types

    # Verify serialization
    rep_dict = report.to_dict()
    assert "drift_score" in rep_dict
    assert "contradictions" in rep_dict
    assert len(rep_dict["contradictions"]) == len(report.contradictions)


def test_counterfactual_simulation_heuristic(mock_drift_vault):
    engine = DriftEngine(mock_drift_vault, provider="heuristic")
    sim = engine.simulate_counterfactual(
        "Never use SQLite WAL mode",
        "Always use SQLite WAL mode for local concurrency",
        "DIRECT_NEGATION"
    )
    assert isinstance(sim, str)
    assert len(sim) > 30
    assert "Counterfactual simulation" in sim


def test_resolve_contradiction_supersede_belief(mock_drift_vault):
    engine = DriftEngine(mock_drift_vault)
    report = engine.analyze(recent_sessions_count=10, include_tasks=False, include_anchors=False)

    # Find the contradiction for SQLite WAL
    contra = next((c for c in report.contradictions if c.target_identifier == "SQLite Concurrency"), None)
    assert contra is not None

    # Resolve by superseding the belief
    res = engine.resolve_contradiction(contra, "supersede_belief", resolution_notes="Adopted rollback journal")
    assert res["status"] == "success"
    assert contra.status == "RESOLVED"

    # Verify belief is superseded in Chitrapat
    beliefs = mock_drift_vault.get_sheet(SHEET_BELIEFS)
    target = next((b for b in beliefs if b.get("Topic") == "SQLite Concurrency"), None)
    assert target is not None
    assert is_superseded(target)


def test_resolve_contradiction_revert_and_quarantine(mock_drift_vault):
    engine = DriftEngine(mock_drift_vault)
    report = engine.analyze(recent_sessions_count=10, include_tasks=False, include_anchors=False)
    contra = report.contradictions[0]

    # Test quarantine action
    res_q = engine.resolve_contradiction(contra, "quarantine")
    assert res_q["status"] == "success"
    assert contra.status == "QUARANTINED"

    # Verify in Corrections sheet (quarantined items pending review)
    q_items = mock_drift_vault.get_sheet(SHEET_CORRECTIONS)
    assert len(q_items) >= 1
    assert any("Pending" in str(item.get("Status", "")) for item in q_items)

    # Test revert_decision action
    res_r = engine.resolve_contradiction(contra, "revert_decision")
    assert res_r["status"] == "success"

    # Verify in Session Log
    sessions = mock_drift_vault.get_sheet(SHEET_SESSION_LOG)
    assert any("Reverted decision:" in str(s.get("Decisions Made", "")) for s in sessions)


def test_morning_brief_integration_with_drift(mock_drift_vault):
    brief = generate_morning_brief(mock_drift_vault)

    assert "drift_score" in brief
    assert "drift_alerts" in brief
    assert brief["drift_score"] > 0
    assert len(brief["drift_alerts"]) > 0

    terminal_output = render_terminal(brief)
    assert "Cognitive Drift Alerts" in terminal_output
    assert "yantra resolve" in terminal_output


def test_nidra_consolidation_integration_with_drift(mock_drift_vault):
    consolidator = NidraConsolidator(mock_drift_vault)
    telemetry = consolidator.consolidate(dry_run=True, provider="heuristic")

    assert "drift_report" in telemetry
    dr = telemetry["drift_report"]
    assert dr is not None
    assert "drift_score" in dr
    assert "contradictions" in dr


def test_cli_drift_scan_and_resolve(mock_drift_vault, monkeypatch, capsys):
    from openyantra.cli import main

    ods_file = str(mock_drift_vault.path)

    # 1. Test `yantra drift scan --json`
    monkeypatch.setattr("sys.argv", ["yantra", "--file", ods_file, "drift", "scan", "--json"])
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code == 0
    captured = capsys.readouterr()
    json_start = captured.out.find("{")
    assert json_start != -1
    report_json = json.loads(captured.out[json_start:])
    assert "drift_score" in report_json
    assert len(report_json["contradictions"]) > 0

    # 2. Test `yantra resolve --action dismiss`
    monkeypatch.setattr("sys.argv", ["yantra", "--file", ods_file, "resolve", "--action", "dismiss"])
    with pytest.raises(SystemExit) as excinfo2:
        main()
    assert excinfo2.value.code == 0
    captured_res = capsys.readouterr()
    assert "OpenYantra Cognitive Drift Resolver" in captured_res.out
    assert "All selected resolutions applied" in captured_res.out
