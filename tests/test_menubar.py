"""
tests/test_menubar.py -- Unit tests for Ambient OS Menu Bar and Workspace Auto-Detection
OpenYantra v6.4.0 ("Samsthana")
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from openyantra.core import OpenYantra
from openyantra.menubar import (
    YantraMenuBar,
    create_tray_icon_image,
    reveal_in_file_manager,
)
from openyantra.workspace_detector import (
    WorkspaceContext,
    WorkspaceDetector,
    extract_project_from_title,
)


# ── Title Parsing Tests ───────────────────────────────────────────────────────

def test_extract_project_from_title_vscode():
    assert extract_project_from_title("core.py — openyantra — Visual Studio Code") == "openyantra"
    assert extract_project_from_title("openyantra — Visual Studio Code") == "openyantra"
    assert extract_project_from_title("openyantra (Workspace) — Visual Studio Code") == "openyantra"


def test_extract_project_from_title_cursor():
    assert extract_project_from_title("● proxy.py — my-agent-tool — Cursor") == "my-agent-tool"
    assert extract_project_from_title("[alpha-project] - Cursor") == "alpha-project"
    assert extract_project_from_title("alpha-project - Cursor") == "alpha-project"


def test_extract_project_from_title_terminal():
    assert extract_project_from_title("user@mac: ~/openyantra") == "openyantra"
    assert extract_project_from_title("~/dev/awesome-app — zsh — 80x24") == "awesome-app"
    assert extract_project_from_title("/var/projects/deep-mind — bash") == "deep-mind"


def test_extract_project_from_title_generic():
    assert extract_project_from_title("Welcome") is None
    assert extract_project_from_title("Untitled-1") is None
    assert extract_project_from_title("") is None
    assert extract_project_from_title(None) is None


# ── WorkspaceContext Serialization ────────────────────────────────────────────

def test_workspace_context_to_dict():
    ctx = WorkspaceContext(
        project="openyantra",
        workspace_dir=Path("/Users/dev/openyantra"),
        ods_path=Path("/Users/dev/openyantra/chitrapat.ods"),
        app_name="Cursor",
        window_title="core.py — openyantra",
        open_loops_count=3,
        active_tasks_count=5,
        beliefs_count=12,
        is_local_ods=True,
        source="app_title:Cursor",
    )
    d = ctx.to_dict()
    assert d["project"] == "openyantra"
    assert d["open_loops_count"] == 3
    assert d["active_tasks_count"] == 5
    assert d["beliefs_count"] == 12
    assert d["is_local_ods"] is True
    assert d["app_name"] == "Cursor"


# ── WorkspaceDetector Tests ───────────────────────────────────────────────────

@pytest.fixture
def mock_workbook(tmp_path):
    ods = tmp_path / "chitrapat.ods"
    oy = OpenYantra(ods)
    oy.bootstrap(user_name="Ambient Dev", occupation="Systems Engineer")
    oy.add_task(task="Ship menubar ambient detection", project="openyantra", priority="High")
    oy.add_open_loop(topic="Optimize osascript polling frequency", related_project="openyantra", priority="High")
    oy.add_task(task="General task", project=None, priority="Medium")
    return oy, ods


def test_detector_with_editor_title(mock_workbook, tmp_path):
    _, ods = mock_workbook
    detector = WorkspaceDetector(default_ods_path=ods)

    with patch.object(
        detector,
        "get_frontmost_app_and_title",
        return_value=("Cursor", "proxy.py — openyantra — Cursor")
    ):
        ctx = detector.detect(start_path=tmp_path)
        assert ctx.project == "openyantra"
        assert ctx.app_name == "Cursor"
        assert ctx.open_loops_count == 1
        assert ctx.active_tasks_count >= 1


def test_detector_with_env_override(mock_workbook, tmp_path):
    _, ods = mock_workbook
    detector = WorkspaceDetector(default_ods_path=ods)

    with patch.dict("os.environ", {"OPENYANTRA_PROJECT": "custom-service"}):
        with patch.object(detector, "get_frontmost_app_and_title", return_value=(None, None)):
            ctx = detector.detect(start_path=tmp_path)
            assert ctx.project == "custom-service"
            assert ctx.source == "env:OPENYANTRA_PROJECT"


def test_detector_local_chitrapat_discovery(tmp_path):
    # Create a project dir with its own chitrapat.ods
    proj_dir = tmp_path / "my_project"
    proj_dir.mkdir()
    local_ods = proj_dir / "chitrapat.ods"
    oy = OpenYantra(local_ods)
    oy.bootstrap(user_name="Project Dev", occupation="Engineer")

    global_ods = tmp_path / "global.ods"
    detector = WorkspaceDetector(default_ods_path=global_ods)

    found = detector.find_local_chitrapat(proj_dir)
    assert found == local_ods


# ── YantraMenuBar Tests ───────────────────────────────────────────────────────

def test_tray_icon_generation():
    img_zero = create_tray_icon_image(active_loops=0)
    assert img_zero is not None
    assert img_zero.size == (64, 64)

    img_active = create_tray_icon_image(active_loops=4)
    assert img_active is not None
    assert img_active.size == (64, 64)


def test_menubar_rescan_and_callback(mock_workbook, tmp_path):
    _, ods = mock_workbook
    callback_mock = MagicMock()

    app = YantraMenuBar(
        default_ods_path=ods,
        poll_interval=1.0,
        on_workspace_change=callback_mock
    )

    ctx = app.rescan()
    assert ctx is not None
    assert ctx.ods_path == ods


def test_menubar_quick_capture(mock_workbook, tmp_path):
    _, ods = mock_workbook
    app = YantraMenuBar(default_ods_path=ods)

    # Save note directly
    app._save_inbox_note("Ambient quick thought from menubar")

    oy = OpenYantra(ods)
    sessions = oy.get_sheet("session_log")
    assert len(sessions) > 0
    recent_notes = " ".join(str(r.get("Notes", "")) for r in sessions)
    assert "Ambient quick thought from menubar" in recent_notes


def test_reveal_in_file_manager_mock():
    with patch("subprocess.run") as mock_run:
        p = Path("/tmp/chitrapat.ods")
        res = reveal_in_file_manager(p)
        assert res is True
        assert mock_run.called
