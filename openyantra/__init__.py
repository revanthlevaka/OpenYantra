"""OpenYantra -- The Sacred Memory Machine v7.0.0 (Mandala -- Git-Native Team Memory Mesh)"""

from openyantra.core import (
    OpenYantra,
    WriteRequest,
    WorkbookLockError,
    run_bootstrap_interview,
    is_superseded,
    detect_active_project,
    SHEET_IDENTITY, SHEET_GOALS, SHEET_PROJECTS, SHEET_PEOPLE,
    SHEET_PREFERENCES, SHEET_BELIEFS, SHEET_TASKS, SHEET_OPEN_LOOPS,
    SHEET_SESSION_LOG, SHEET_AGENT_CONFIG, SHEET_LEDGER,
    SHEET_INBOX, SHEET_CORRECTIONS, SHEET_QUARANTINE, SHEET_SECURITY_LOG
)
from openyantra.yantra_nidra import NidraConsolidator, NidraDaemon
from openyantra.yantra_vault import VaultSync
from openyantra.mcp_setup import setup_mcp_config, auto_setup_clients
from openyantra.yantra_git import install_git_hook, ingest_last_commit
from openyantra.desktop import launch_desktop
from openyantra.yantra_tui import render_tui
from openyantra.proxy import YantraGateway
from openyantra.workspace_detector import WorkspaceContext, WorkspaceDetector
from openyantra.menubar import YantraMenuBar
from openyantra.yantra_anchors import CodeAnchor, AnchorReport, AnchorScanner, AnchorLinker
from openyantra.yantra_drift import Contradiction, DriftReport, ContradictionMatrix, DriftEngine
from openyantra.yantra_mesh import GitMeshEngine, SoulMatrix, MeshRecord, MeshSyncReport

__version__ = "7.0.0"
__all__ = [
    "OpenYantra",
    "WriteRequest",
    "WorkbookLockError",
    "run_bootstrap_interview",
    "is_superseded",
    "detect_active_project",
    "NidraConsolidator",
    "NidraDaemon",
    "VaultSync",
    "setup_mcp_config",
    "auto_setup_clients",
    "install_git_hook",
    "ingest_last_commit",
    "launch_desktop",
    "render_tui",
    "YantraGateway",
    "WorkspaceContext",
    "WorkspaceDetector",
    "YantraMenuBar",
    "CodeAnchor",
    "AnchorReport",
    "AnchorScanner",
    "AnchorLinker",
    "Contradiction",
    "DriftReport",
    "ContradictionMatrix",
    "DriftEngine",
    "GitMeshEngine",
    "SoulMatrix",
    "MeshRecord",
    "MeshSyncReport",
    "SHEET_IDENTITY",
    "SHEET_GOALS",
    "SHEET_PROJECTS",
    "SHEET_PEOPLE",
    "SHEET_PREFERENCES",
    "SHEET_BELIEFS",
    "SHEET_TASKS",
    "SHEET_OPEN_LOOPS",
    "SHEET_SESSION_LOG",
    "SHEET_AGENT_CONFIG",
    "SHEET_LEDGER",
    "SHEET_INBOX",
    "SHEET_CORRECTIONS",
    "SHEET_QUARANTINE",
    "SHEET_SECURITY_LOG",
    "__version__"
]
