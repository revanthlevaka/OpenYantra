"""Oyantra -- The Sacred Memory Machine v1.0.0 (Mandala -- Git-Native Team Memory Mesh)"""

from oyantra.core import (
    Oyantra,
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
from oyantra.yantra_nidra import NidraConsolidator, NidraDaemon
from oyantra.yantra_vault import VaultSync
from oyantra.mcp_setup import setup_mcp_config, auto_setup_clients
from oyantra.yantra_git import install_git_hook, ingest_last_commit
from oyantra.desktop import launch_desktop
from oyantra.yantra_tui import render_tui
from oyantra.proxy import YantraGateway
from oyantra.workspace_detector import WorkspaceContext, WorkspaceDetector
from oyantra.menubar import YantraMenuBar
from oyantra.yantra_anchors import CodeAnchor, AnchorReport, AnchorScanner, AnchorLinker
from oyantra.yantra_drift import Contradiction, DriftReport, ContradictionMatrix, DriftEngine
from oyantra.yantra_mesh import GitMeshEngine, SoulMatrix, MeshRecord, MeshSyncReport

__version__ = "1.0.0"
__all__ = [
    "Oyantra",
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
