import pytest
from pathlib import Path
from openyantra.core import OpenYantra, SHEET_TASKS, _ReentrantFileLock, WorkbookLockError

def test_add_task_preserves_caller_provenance(tmp_path):
    workbook = tmp_path / "chitrapat.ods"
    oy = OpenYantra(str(workbook), agent_name="McpAgent")
    
    # Call add_task with explicit agent-observed source
    oy.add_task(
        task="Audit IAM policies",
        confidence="Medium",
        source="Agent-observed"
    )
    
    tasks = oy.get_sheet(SHEET_TASKS)
    target = next((t for t in tasks if t.get("Task") == "Audit IAM policies"), None)
    assert target is not None, "Task must be present in sheet"
    assert target.get("Source") == "Agent-observed", "Source must preserve Agent-observed caller value"
    assert target.get("Confidence") == "Medium", "Confidence must preserve Medium caller value"

def test_file_lock_fails_closed_when_strict(tmp_path):
    # Attempt to lock a path in a non-existent unwritable directory
    invalid_lock_path = tmp_path / "non_existent_subdir" / "cannot_create" / "lockfile.lock"
    lock = _ReentrantFileLock(invalid_lock_path, strict=True)
    with pytest.raises(WorkbookLockError):
        with lock:
            pass
