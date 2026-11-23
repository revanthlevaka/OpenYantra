"""
tests/test_anchors.py -- Unit and Integration tests for Code-Level Semantic Anchoring
OpenYantra v6.5.0 ("Sutra-Baddha")
"""

import pytest

from openyantra.core import OpenYantra, WriteRequest, SHEET_BELIEFS, TODAY
from openyantra.yantra_anchors import (
    AnchorLinker,
    AnchorScanner,
    _extract_symbol_from_regex,
)


# ── Regex and AST Directive Extraction Tests ─────────────────────────────────

def test_anchor_scanner_python_ast(tmp_path):
    py_code = '''"""Module docstring."""
# @yantra:belief("local-first-only")
GLOBAL_CONFIG = {"wal": True}

# @yantra:loop(optimize-cache-read-latency)
def fetch_user_data(user_id: int):
    # @yantra:decision("cache-ttl-10-minutes")
    return {"id": user_id}

class LedgerBridge:
    # @yantra:task("refactor-sqlite-lock")
    def sync_records(self):
        pass
'''
    py_file = tmp_path / "service.py"
    py_file.write_text(py_code, encoding="utf-8")

    scanner = AnchorScanner(tmp_path)
    anchors = scanner.scan_file(py_file)

    assert len(anchors) == 4

    # 1. Module-level belief
    assert anchors[0].kind == "belief"
    assert anchors[0].identifier == "local-first-only"
    assert anchors[0].language == "python"

    # 2. Function-level loop
    assert anchors[1].kind == "loop"
    assert anchors[1].identifier == "optimize-cache-read-latency"
    assert anchors[1].symbol_name == "fetch_user_data"

    # 3. Inner decision
    assert anchors[2].kind == "decision"
    assert anchors[2].identifier == "cache-ttl-10-minutes"
    assert anchors[2].symbol_name == "fetch_user_data"

    # 4. Method-level task
    assert anchors[3].kind == "task"
    assert anchors[3].identifier == "refactor-sqlite-lock"
    assert anchors[3].symbol_name == "LedgerBridge.sync_records"


def test_anchor_scanner_multilanguage_comments(tmp_path):
    # TypeScript file
    ts_code = """
    // @yantra:belief(zero-retention-routing)
    export async function routePrompt(prompt: string) {
        // @yantra(loop="sub-5ms-latency")
        return true;
    }
    """
    ts_file = tmp_path / "router.ts"
    ts_file.write_text(ts_code, encoding="utf-8")

    # Rust file
    rs_code = """
    // @yantra:principle("offline-first")
    pub fn execute_wal() {
        // @yantra:task("verify-checksums")
    }
    """
    rs_file = tmp_path / "engine.rs"
    rs_file.write_text(rs_code, encoding="utf-8")

    scanner = AnchorScanner(tmp_path)
    report = scanner.scan()

    assert report.scanned_files == 2
    assert len(report.anchors) == 4

    kinds = [a.kind for a in report.anchors]
    assert kinds.count("belief") == 2  # 'principle' is normalized to 'belief'
    assert kinds.count("loop") == 1
    assert kinds.count("task") == 1


def test_extract_symbol_from_regex_heuristics():
    lines_ts = [
        "// @yantra:loop(test)",
        "export function calculateMetrics(a: number) {",
        "  return a * 2;",
        "}",
    ]
    sym = _extract_symbol_from_regex(lines_ts, 0)
    assert sym == "calculateMetrics"

    lines_rust = [
        "// @yantra:belief(fast)",
        "pub fn verify_signature(data: &[u8]) -> bool {",
        "  true",
        "}",
    ]
    sym_rs = _extract_symbol_from_regex(lines_rust, 0)
    assert sym_rs == "verify_signature"

    lines_go = [
        "// @yantra:task(serve)",
        "func StartGatewayListener(port int) error {",
        "  return nil",
        "}",
    ]
    sym_go = _extract_symbol_from_regex(lines_go, 0)
    assert sym_go == "StartGatewayListener"


# ── AnchorLinker & Chitrapat Memory Verification Tests ───────────────────────

@pytest.fixture
def mock_memory_vault(tmp_path):
    ods = tmp_path / "chitrapat.ods"
    oy = OpenYantra(ods)
    oy.bootstrap(user_name="Anchor Dev", occupation="Staff Engineer")

    # 1. Add active belief
    oy.request_write(WriteRequest(
        oy.agent_name,
        SHEET_BELIEFS,
        "add",
        fields={
            "Topic": "SQLite WAL Mode",
            "Position": "Always use WAL mode for local concurrency",
            "Confidence": "High",
            "Domain": "Architecture",
            "Last Updated": TODAY,
            "Notes": "Sub-millisecond writes",
            "Source": "User-stated",
            "Importance": 8,
        },
        confidence="High",
        source="User-stated",
        importance=8,
    ))

    # Let's write directly using oy helpers
    oy.add_open_loop(
        topic="Optimize cache read latency",
        context="Keep sub-5ms read speeds",
        priority="High",
        related_project="openyantra"
    )
    oy.add_open_loop(
        topic="Legacy migration cleanup",
        context="Done and resolved",
        priority="Low",
        related_project="openyantra"
    )
    # Resolve the second loop
    oy.resolve_open_loop(topic="Legacy migration cleanup", resolution="Cleaned up deprecated tables")

    oy.add_task(task="Refactor SQLite lock", project="openyantra", priority="High")
    oy.add_task(task="Old completed task", project="openyantra", priority="Low", status="Done")

    oy.log_session(
        topics=["Architecture Sync"],
        decisions=["Rule: Zero external network telemetry"]
    )

    return oy, ods


def test_anchor_linker_status_resolution(mock_memory_vault, tmp_path):
    oy, _ = mock_memory_vault

    test_file = tmp_path / "app.py"
    test_file.write_text(
        """
# @yantra:loop("Optimize cache read latency")
def cache_engine():
    pass

# @yantra:loop("Legacy migration cleanup")
def legacy_table():
    pass

# @yantra:task("Refactor SQLite lock")
def acquire_lock():
    pass

# @yantra:decision("Zero external network telemetry")
def network_guard():
    pass

# @yantra:belief("Non-existent ghost principle")
def ghost_function():
    pass
""",
        encoding="utf-8",
    )

    scanner = AnchorScanner(tmp_path)
    raw_report = scanner.scan()
    assert len(raw_report.anchors) == 5

    linker = AnchorLinker(oy)
    report = linker.link_report(raw_report)

    status_map = {a.identifier: a.status for a in report.anchors}

    # 1. Active open loop -> linked
    assert status_map["Optimize cache read latency"] == "linked"

    # 2. Resolved open loop -> resolved
    assert status_map["Legacy migration cleanup"] == "resolved"

    # 3. Active task -> linked
    assert status_map["Refactor SQLite lock"] == "linked"

    # 4. Decision in session log -> linked
    assert status_map["Zero external network telemetry"] == "linked"

    # 5. Non-existent belief -> orphan
    assert status_map["Non-existent ghost principle"] == "orphan"


def test_anchor_linker_trace_and_health(mock_memory_vault, tmp_path):
    oy, _ = mock_memory_vault

    code_file = tmp_path / "security.py"
    code_file.write_text(
        """
# @yantra:decision("Zero external network telemetry")
def enforce_offline_boundary():
    pass

# @yantra:loop("Unrecorded phantom loop")
def phantom_work():
    pass
""",
        encoding="utf-8",
    )

    scanner = AnchorScanner(tmp_path)
    raw_report = scanner.scan()
    linker = AnchorLinker(oy)
    report = linker.link_report(raw_report)

    # Test trace
    traces = linker.trace_symbol("enforce_offline_boundary", report=report)
    assert len(traces) == 1
    assert traces[0].identifier == "Zero external network telemetry"
    assert traces[0].status == "linked"

    # Test health check
    is_healthy, warnings = linker.check_health(report)
    assert is_healthy is False
    assert len(warnings) == 1
    assert "Unrecorded phantom loop" in warnings[0]


def test_cli_anchor_scan_and_check(mock_memory_vault, tmp_path, monkeypatch, capsys):
    _, ods = mock_memory_vault
    from openyantra.cli import main

    code_file = tmp_path / "valid.py"
    code_file.write_text(
        """
# @yantra:decision("Zero external network telemetry")
def secure_fn():
    pass
""",
        encoding="utf-8",
    )

    # 1. Test json scan
    test_args = ["yantra", "--file", str(ods), "anchor", "scan", str(tmp_path), "--json"]
    monkeypatch.setattr("sys.argv", test_args)

    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert "total_anchors" in captured.out
    assert "Zero external network telemetry" in captured.out

    # 2. Test trace
    trace_args = ["yantra", "--file", str(ods), "anchor", "trace", "secure_fn", "--path", str(tmp_path)]
    monkeypatch.setattr("sys.argv", trace_args)
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    captured_trace = capsys.readouterr()
    assert "secure_fn" in captured_trace.out
    assert "LINKED" in captured_trace.out

