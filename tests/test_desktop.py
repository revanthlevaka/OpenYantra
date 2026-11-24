"""
Unit tests for OpenYantra Desktop App and HUD (v7.1.0).
"""

import pytest
from starlette.testclient import TestClient
from openyantra.core import OpenYantra
from openyantra.yantra_ui import app, set_oy
from openyantra.desktop import is_port_open


@pytest.fixture
def mock_oy(tmp_path, monkeypatch):
    oy_file = tmp_path / "chitrapat.ods"
    oy = OpenYantra(oy_file)
    oy.bootstrap(user_name="Desktop Tester", occupation="Engineer")
    set_oy(oy)
    monkeypatch.setenv("OPENYANTRA_FILE", str(oy_file))
    return oy


def test_hud_endpoint(mock_oy):
    client = TestClient(app)
    res = client.get("/hud")
    assert res.status_code == 200
    assert "OpenYantra HUD" in res.text
    assert "capture-input" in res.text
    assert "recall-input" in res.text
    assert "anchors-input" in res.text
    assert "v7.1.0" in res.text


def test_dashboard_v7_panes(mock_oy):
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    assert "v7.1.0" in res.text
    assert 'id="gateway"' in res.text
    assert 'id="anchors"' in res.text
    assert 'id="drift"' in res.text
    assert 'id="mesh"' in res.text


def test_desktop_v7_api_endpoints(mock_oy):
    client = TestClient(app)

    # 1. Gateway stats
    gw_res = client.get("/api/gateway/stats")
    assert gw_res.status_code == 200
    gw_data = gw_res.json()
    assert "port" in gw_data
    assert "endpoint" in gw_data
    assert "upstream" in gw_data

    # 2. Anchors list
    anc_res = client.get("/api/anchors/list")
    assert anc_res.status_code == 200
    anc_data = anc_res.json()
    assert "total_anchors" in anc_data

    # 3. Drift status
    drf_res = client.get("/api/drift/status")
    assert drf_res.status_code == 200
    drf_data = drf_res.json()
    assert "drift_score" in drf_data
    assert "contradictions" in drf_data

    # 4. Drift resolve endpoint
    resolve_res = client.post("/api/drift/resolve", json={"index": 0, "action": "accept_b"})
    assert resolve_res.status_code == 200
    resolve_data = resolve_res.json()
    assert "status" in resolve_data
    assert resolve_data["index"] == 0

    # 5. Mesh status
    msh_res = client.get("/api/mesh/status")
    assert msh_res.status_code == 200
    msh_data = msh_res.json()
    assert "active_role" in msh_data
    assert "roles" in msh_data


def test_is_port_open():
    # An unused high port should return False
    assert is_port_open(59123) is False


def test_desktop_daemon_spawn(tmp_path, monkeypatch):
    from openyantra.desktop import launch_desktop

    oy_file = tmp_path / "chitrapat.ods"
    oy = OpenYantra(oy_file)
    oy.bootstrap(user_name="Daemon Desktop Tester", occupation="Engineer")

    # Mock ensure_server_running and webbrowser so no actual process or browser opens
    monkeypatch.setattr("openyantra.desktop.ensure_server_running", lambda *args, **kwargs: None)
    monkeypatch.setattr("webbrowser.open", lambda *args, **kwargs: True)

    # Launch desktop with daemon=True, proxy=True, menubar=True
    launch_desktop(oy_file=str(oy_file), mode="hud", daemon=True, proxy=True, menubar=True)
