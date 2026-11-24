import pytest
from pathlib import Path
from openyantra.core import OpenYantra, SHEET_BELIEFS

def test_tombstone_permits_new_position_on_same_topic(tmp_path):
    workbook = tmp_path / "chitrapat.ods"
    oy = OpenYantra(str(workbook), agent_name="TestAgent")
    
    # Add initial belief on ORM choice
    res1 = oy.add_belief(topic="Database ORM", position="Use Prisma for all relational models")
    assert res1.get("status") in ("written", "queued"), f"Failed to add initial belief: {res1}"
    
    # Supersede the initial belief
    oy.supersede_belief("Database ORM", superseded_by="Team decision to migrate to Drizzle")
    
    # Attempting to re-add the exact same superseded position must be rejected by tombstone
    res_repeat = oy.add_belief(topic="Database ORM", position="Use Prisma for all relational models")
    assert res_repeat.get("status") == "rejected", "Re-adding exact superseded position must be rejected"
    assert "Tombstone conflict" in res_repeat.get("reason", "")
    
    # Adding a new successor position under the same topic must be accepted
    res_successor = oy.add_belief(topic="Database ORM", position="Use Drizzle for high performance SQL")
    assert res_successor.get("status") in ("written", "queued"), "New position on same topic must be accepted"
