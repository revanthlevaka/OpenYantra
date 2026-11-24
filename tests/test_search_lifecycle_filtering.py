import pytest
from pathlib import Path
from openyantra.core import OpenYantra

def test_search_filters_done_tasks_and_resolved_loops(tmp_path):
    workbook = tmp_path / "chitrapat.ods"
    oy = OpenYantra(str(workbook), agent_name="TestAgent")
    
    # Add active task and completed task
    oy.add_task(task="Implement OAuth2 token rotation", status="Pending", importance=8)
    oy.add_task(task="Implement OAuth2 basic login", status="Done", importance=8)
    
    # Add active loop and resolved loop
    oy.add_open_loop(topic="Database migration to Postgres", context="Active investigation", importance=8)
    oy.add_open_loop(topic="Database backup script setup", context="Initial setup", importance=8)
    oy.resolve_open_loop(topic="Database backup script setup", resolution="Completed and cron scheduled")
    
    # Sync index
    oy._ensure_vidyakosha().sync(workbook)
    
    # Default search should exclude completed items
    results = oy.search("OAuth2", top_k=10)
    texts = [str(r.get("text", "") or r.get("row", {})) for r in results]
    assert any("token rotation" in t for t in texts), "Active task should be present in search"
    assert not any("basic login" in t for t in texts), "Done tasks must be filtered from default search"
    
    loop_results = oy.search("Database", top_k=10)
    loop_texts = [str(r.get("text", "") or r.get("row", {})) for r in loop_results]
    assert any("migration to Postgres" in t for t in loop_texts), "Active loop should be present in search"
    assert not any("backup script setup" in t for t in loop_texts), "Resolved loops must be filtered from default search"
    
    # Search with include_completed=True should return both
    all_results = oy.search("OAuth2", top_k=10, include_completed=True)
    all_texts = [str(r.get("text", "") or r.get("row", {})) for r in all_results]
    assert any("token rotation" in t for t in all_texts)
    assert any("basic login" in t for t in all_texts), "Done task must be returned when include_completed=True"
