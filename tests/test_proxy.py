"""
tests/test_proxy.py -- Unit and Integration tests for OpenYantra Transparent Memory Gateway (v6.3.0).
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from starlette.testclient import TestClient

from openyantra.core import OpenYantra
from openyantra.proxy import (
    YantraGateway,
    extract_user_prompt,
    inject_memory_context,
)


@pytest.fixture
def mock_oy(tmp_path):
    oy_file = tmp_path / "chitrapat.ods"
    oy = OpenYantra(oy_file)
    oy.bootstrap(user_name="Gateway Dev", occupation="Systems Architect")
    # Add a belief and an open loop for context injection tests
    oy.log_session(
        topics=["Gateway Architecture"],
        decisions=["Rule: Always use SQLite WAL for local proxy latency"]
    )
    oy.add_open_loop(topic="Optimize streaming proxy latency", context="Target <3ms")
    return oy


# ── Helper Unit Tests ─────────────────────────────────────────────────────────

def test_extract_user_prompt_string():
    messages = [
        {"role": "system", "content": "You are an assistant."},
        {"role": "user", "content": "How do I configure OpenYantra?"},
        {"role": "assistant", "content": "Run yantra bootstrap."},
        {"role": "user", "content": "Can I use it with Cursor?"}
    ]
    prompt = extract_user_prompt(messages)
    assert prompt == "Can I use it with Cursor?"


def test_extract_user_prompt_multimodal():
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Inspect this diagram and "},
                {"type": "image_url", "image_url": {"url": "http://example.com/img.png"}},
                {"type": "text", "text": "explain the proxy flow."}
            ]
        }
    ]
    prompt = extract_user_prompt(messages)
    assert prompt == "Inspect this diagram and explain the proxy flow."


def test_extract_user_prompt_empty():
    assert extract_user_prompt([]) == ""
    assert extract_user_prompt([{"role": "system", "content": "System only"}]) == ""


def test_inject_memory_context_into_existing_system():
    messages = [
        {"role": "system", "content": "You are a helpful coding assistant."},
        {"role": "user", "content": "Hello"}
    ]
    memory_md = "## 🧠 Beliefs\n- Always use SQLite WAL"
    injected = inject_memory_context(messages, memory_md)

    assert len(injected) == 2
    assert injected[0]["role"] == "system"
    assert "You are a helpful coding assistant." in injected[0]["content"]
    assert "<yantra_memory>" in injected[0]["content"]
    assert "Always use SQLite WAL" in injected[0]["content"]
    assert "</yantra_memory>" in injected[0]["content"]


def test_inject_memory_context_prepends_when_no_system():
    messages = [
        {"role": "user", "content": "Hello world"}
    ]
    memory_md = "## 🔓 Open Loops\n- Optimize proxy"
    injected = inject_memory_context(messages, memory_md)

    assert len(injected) == 2
    assert injected[0]["role"] == "system"
    assert "<yantra_memory>" in injected[0]["content"]
    assert injected[1]["role"] == "user"


def test_inject_memory_context_noop_on_empty():
    messages = [{"role": "user", "content": "Hello"}]
    injected = inject_memory_context(messages, "")
    assert injected == messages


# ── Gateway Integration Tests ─────────────────────────────────────────────────

def test_gateway_health_endpoint(mock_oy):
    gw = YantraGateway(mock_oy, upstream_url="http://mock-upstream:8000/v1")
    client = TestClient(gw.app)

    resp = client.get("/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "openyantra-gateway"
    assert data["version"] == "6.3.0"
    assert "upstream" in data
    assert "active_project" in data


def test_gateway_landing_page(mock_oy):
    gw = YantraGateway(mock_oy)
    client = TestClient(gw.app)

    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "OpenYantra Memory Gateway" in resp.text
    assert "Base URL: http://127.0.0.1:7332/v1" in resp.text


def test_gateway_models_endpoint_fallback(mock_oy):
    gw = YantraGateway(mock_oy, upstream_url="http://invalid-upstream:9999/v1")
    client = TestClient(gw.app)

    resp = client.get("/v1/models")
    assert resp.status_code == 200
    data = resp.json()
    model_ids = [m["id"] for m in data.get("data", [])]
    assert "openyantra-memory-proxy" in model_ids
    assert "claude-3-5-sonnet" in model_ids


def test_gateway_unary_chat_completion_with_memory_injection(mock_oy):
    gw = YantraGateway(mock_oy, upstream_url="http://mock-upstream/v1")
    client = TestClient(gw.app)

    captured_payload = None

    async def mock_post(url, json=None, headers=None):
        nonlocal captured_payload
        captured_payload = json
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = b'{"id":"chatcmpl-123","choices":[{"message":{"role":"assistant","content":"Configured with SQLite WAL."}}]}'
        mock_resp.headers = {"Content-Type": "application/json"}
        import json as _py_json
        mock_resp.json = MagicMock(return_value=_py_json.loads(mock_resp.content.decode("utf-8")))
        return mock_resp

    with patch("httpx.AsyncClient.post", side_effect=mock_post):
        req_payload = {
            "model": "gpt-4o",
            "messages": [
                {"role": "user", "content": "What is our database configuration for proxy?"}
            ],
            "stream": False
        }
        resp = client.post("/v1/chat/completions", json=req_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "choices" in data

        # Verify that memory context was injected into the payload forwarded upstream
        assert captured_payload is not None
        system_msgs = [m for m in captured_payload["messages"] if m["role"] == "system"]
        assert len(system_msgs) >= 1
        assert "<yantra_memory>" in system_msgs[0]["content"]


def test_gateway_bypass_header(mock_oy):
    gw = YantraGateway(mock_oy, upstream_url="http://mock-upstream/v1")
    client = TestClient(gw.app)

    captured_payload = None

    async def mock_post(url, json=None, headers=None):
        nonlocal captured_payload
        captured_payload = json
        mock_resp = MagicMock(
            status_code=200,
            content=b'{"choices":[{"message":{"content":"Direct answer"}}]}',
            headers={"Content-Type": "application/json"}
        )
        mock_resp.json = MagicMock(return_value={"choices":[{"message":{"content":"Direct answer"}}]})
        return mock_resp

    with patch("httpx.AsyncClient.post", side_effect=mock_post):
        req_payload = {
            "model": "gpt-4o",
            "messages": [{"role": "user", "content": "Just a normal prompt"}],
            "stream": False
        }
        # Pass bypass header
        resp = client.post(
            "/v1/chat/completions",
            json=req_payload,
            headers={"X-Yantra-Bypass": "true"}
        )
        assert resp.status_code == 200
        assert captured_payload is not None
        # Verify no system message or yantra_memory was injected
        system_msgs = [m for m in captured_payload["messages"] if m["role"] == "system"]
        assert len(system_msgs) == 0


def test_gateway_passive_harvesting(mock_oy):
    gw = YantraGateway(mock_oy, enable_harvesting=True)

    # Trigger passive harvesting turn directly
    import asyncio
    asyncio.run(
        gw._async_harvest_turn(
            user_prompt="Let's decide on the cache strategy.",
            assistant_response="Agreed to: We decided to use Redis for transient sessions.",
            project_scope="OpenYantra"
        )
    )

    # Verify session log entry was created
    sessions = mock_oy.get_sheet("Session Log")
    assert len(sessions) >= 1
    last_s = sessions[-1]
    assert "Redis for transient sessions" in str(last_s.get("Decisions Made", ""))
