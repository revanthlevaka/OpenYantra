from pathlib import Path
from openyantra.core import OpenYantra
from openyantra.cognitive_db import CognitiveMemoryStore
import openyantra.cognitive_mcp as mcp_mod

def test_cognitive_memories_recalled_in_context(tmp_path):
    workbook = tmp_path / "chitrapat.ods"
    oy = OpenYantra(str(workbook), agent_name="TestAgent")
    
    # Store a cognitive note via CognitiveMemoryStore
    cog_path = tmp_path / "cognitive_memories.json"
    store = CognitiveMemoryStore(cog_path)
    store.write(
        key="auth_migration_rule",
        type_val="decision",
        agent="ArchitectAgent",
        content="Always use JWT Bearer tokens with RS256 signing for internal auth",
        tags=["auth", "security"]
    )
    
    # Verify build_context_markdown contains the cognitive note
    ctx = oy.build_context_markdown(cognitive_store=store)
    assert "Always use JWT Bearer tokens with RS256 signing" in ctx
    assert "Agent Notes" in ctx or "Working Memory" in ctx

def test_get_system_context_schema_declares_project_scope():
    # Find get_system_context tool in MCP tools list
    tool = next((t for t in mcp_mod.TOOLS if t["name"] == "get_system_context"), None)
    assert tool is not None, "get_system_context tool must be registered"
    props = tool["inputSchema"].get("properties", {})
    assert "project" in props, "get_system_context schema must declare project property"
    assert "top_k" in props, "get_system_context schema must declare top_k property"

def test_cognitive_memory_write_logs_audit_ledger(tmp_path, monkeypatch):
    from openyantra.core import SHEET_LEDGER
    workbook = tmp_path / "chitrapat.ods"
    oy = OpenYantra(str(workbook), agent_name="TestAgent")
    oy.bootstrap(user_name="Tester", occupation="Engineer")

    cog_path = tmp_path / "cognitive_memories.json"
    store = CognitiveMemoryStore(cog_path)

    monkeypatch.setattr(mcp_mod, "oy", oy)

    # Call handle_call_tool with memory_write
    resp = mcp_mod.handle_call_tool(
        req_id="req_test_write",
        params={
            "name": "memory_write",
            "arguments": {
                "key": "deploy_strategy",
                "type": "decision",
                "agent": "DevOpsBot",
                "content": "Deploy canary releases with 10% traffic slice",
                "tags": ["deploy", "ci-cd"]
            }
        },
        store=store
    )
    assert resp is not None
    assert "error" not in resp

    # Verify audit log in SHEET_LEDGER
    ledger = oy.get_sheet(SHEET_LEDGER)
    assert len(ledger) > 0, "Ledger must contain audit entries"
    target = next((entry for entry in ledger if "deploy_strategy" in str(entry.get("Row Identifier") or "")), None)
    assert target is not None, "Ledger must record audit entry for cognitive memory write"
    assert "written" in str(target.get("Status") or "")
