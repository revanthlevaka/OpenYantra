"""
workspace_detector.py -- Ambient OS Workspace & Frontmost Application Detector
OpenYantra v6.4.0 ("Samsthana")

Senses the developer's active workspace and frontmost editor/terminal
across macOS, Linux, and Windows, automatically linking OpenYantra
to the corresponding project and local ground truth .chitrapat.ods.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("openyantra.ambient")

# Known IDE / Editor process names
CODE_EDITORS = {
    "code",
    "cursor",
    "windsurf",
    "sublime_text",
    "sublime text",
    "pycharm",
    "intellij idea",
    "webstorm",
    "clion",
    "xcode",
    "zed",
    "neovide",
    "emacs",
}

# Known Terminal process names
TERMINAL_APPS = {
    "terminal",
    "iterm",
    "iterm2",
    "alacritty",
    "kitty",
    "wezterm",
    "hyper",
    "warp",
}


@dataclass
class WorkspaceContext:
    """Represents the actively sensed developer workspace and cognitive state."""
    project: str
    workspace_dir: Optional[Path] = None
    ods_path: Optional[Path] = None
    app_name: Optional[str] = None
    window_title: Optional[str] = None
    open_loops_count: int = 0
    active_tasks_count: int = 0
    beliefs_count: int = 0
    is_local_ods: bool = False
    source: str = "default"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project": self.project,
            "workspace_dir": str(self.workspace_dir) if self.workspace_dir else None,
            "ods_path": str(self.ods_path) if self.ods_path else None,
            "app_name": self.app_name,
            "window_title": self.window_title,
            "open_loops_count": self.open_loops_count,
            "active_tasks_count": self.active_tasks_count,
            "beliefs_count": self.beliefs_count,
            "is_local_ods": self.is_local_ods,
            "source": self.source,
        }


def extract_project_from_title(title: str, app_name: Optional[str] = None) -> Optional[str]:
    """
    Extracts project/repository name from an active window title.
    Supports VS Code, Cursor, Windsurf, JetBrains, Xcode, and terminal paths.
    """
    if not title or not title.strip():
        return None

    cleaned = title.strip()

    # Common prefixes to strip: dirty marker (●), notification counts, etc.
    cleaned = re.sub(r"^[●*]\s*", "", cleaned)

    # 1. Check for directory path inside terminal titles: e.g. "user@host: ~/openyantra" or "~/dev/openyantra — zsh"
    path_match = re.search(r"(?:^|[\s:])((?:~|\/|[a-zA-Z]:\\)[\w\-./\\]+)", cleaned)
    if path_match:
        cand_path = path_match.group(1).rstrip("/\\")
        cand_name = Path(os.path.expanduser(cand_path)).name
        if cand_name and not cand_name.startswith("."):
            return cand_name

    # 2. Split on common delimiters used in editor window titles: ' — ', ' - ', ' – '
    parts = [p.strip() for p in re.split(r"\s+[—–-]\s+", cleaned) if p.strip()]

    # If application suffix exists at the end (e.g. 'Visual Studio Code', 'Cursor', 'Windsurf'), discard it
    app_suffixes = {
        "visual studio code",
        "code",
        "cursor",
        "windsurf",
        "sublime text",
        "xcode",
        "zed",
    }
    if parts and parts[-1].lower() in app_suffixes:
        parts.pop()

    if not parts:
        return None

    # Handle VS Code / Cursor workspace pattern:
    # Pattern A: "filename — project_name" -> last item is project
    # Pattern B: "project_name (Workspace)" -> strip (Workspace)
    candidate = parts[-1]
    candidate = re.sub(r"\s*\((?:workspace|folder)\)$", "", candidate, flags=re.IGNORECASE).strip()
    candidate = candidate.strip("[]")

    # If candidate looks like a file name with extension (e.g. "core.py"), check previous part
    if re.search(r"\.[a-zA-Z0-9]{1,6}$", candidate) and len(parts) > 1:
        prev = parts[-2].strip("[]")
        prev = re.sub(r"\s*\((?:workspace|folder)\)$", "", prev, flags=re.IGNORECASE).strip()
        if prev and not re.search(r"\.[a-zA-Z0-9]{1,6}$", prev):
            return prev

    # Discard non-project titles like "Untitled-1", "Welcome", "New Tab", "Terminal"
    generic_titles = {"welcome", "untitled", "new tab", "terminal", "zsh", "bash", "settings"}
    cand_lower = candidate.lower()
    if cand_lower in generic_titles or cand_lower.startswith("untitled"):
        return None

    return candidate if candidate else None


class WorkspaceDetector:
    """
    Senses active desktop environment, frontmost applications, and associated projects.
    """

    def __init__(self, default_ods_path: Optional[Path] = None):
        self.default_ods_path = default_ods_path or (Path.home() / "openyantra" / "chitrapat.ods")
        self._has_explicit_default = default_ods_path is not None

    def get_frontmost_app_and_title(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Retrieves the name of the frontmost process and its active window title.
        Safe against permission errors; returns (None, None) when unavailable.
        """
        if sys.platform == "darwin":
            return self._get_frontmost_macos()
        elif sys.platform.startswith("linux"):
            return self._get_frontmost_linux()
        elif sys.platform == "win32":
            return self._get_frontmost_windows()
        return None, None

    def _get_frontmost_macos(self) -> Tuple[Optional[str], Optional[str]]:
        """Queries frontmost process and window title via osascript on macOS."""
        script = (
            'tell application "System Events"\n'
            '    set frontProc to first application process whose frontmost is true\n'
            '    set procName to name of frontProc\n'
            '    set winTitle to ""\n'
            '    try\n'
            '        set winTitle to name of front window of frontProc\n'
            '    end try\n'
            '    return procName & "|||" & winTitle\n'
            'end tell'
        )
        try:
            res = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            if res.returncode == 0 and res.stdout.strip():
                out = res.stdout.strip()
                if "|||" in out:
                    proc_name, win_title = out.split("|||", 1)
                    return proc_name.strip() or None, win_title.strip() or None
                return out.strip() or None, None
        except Exception as e:
            logger.debug(f"[Ambient] macOS osascript inspection skipped: {e}")
        return None, None

    def _get_frontmost_linux(self) -> Tuple[Optional[str], Optional[str]]:
        """Queries active window on Linux using xdotool if available."""
        if shutil.which("xdotool"):
            try:
                res_title = subprocess.run(
                    ["xdotool", "getactivewindow", "getwindowname"],
                    capture_output=True,
                    text=True,
                    timeout=1.0,
                )
                res_pid = subprocess.run(
                    ["xdotool", "getactivewindow", "getwindowpid"],
                    capture_output=True,
                    text=True,
                    timeout=1.0,
                )
                title = res_title.stdout.strip() if res_title.returncode == 0 else None
                app = None
                if res_pid.returncode == 0 and res_pid.stdout.strip():
                    pid = res_pid.stdout.strip()
                    comm_path = Path(f"/proc/{pid}/comm")
                    if comm_path.exists():
                        app = comm_path.read_text().strip()
                return app, title
            except Exception as e:
                logger.debug(f"[Ambient] Linux xdotool inspection skipped: {e}")
        return None, None

    def _get_frontmost_windows(self) -> Tuple[Optional[str], Optional[str]]:
        """Queries frontmost window on Windows using PowerShell."""
        ps_cmd = (
            '$proc = Get-Process | Where-Object { $_.MainWindowHandle -eq (Get-Process -Id $PID).MainWindowHandle }; '
            'if ($proc) { "$($proc.ProcessName)|||$($proc.MainWindowTitle)" }'
        )
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=2.0,
            )
            if res.returncode == 0 and res.stdout.strip() and "|||" in res.stdout:
                proc, title = res.stdout.strip().split("|||", 1)
                return proc.strip() or None, title.strip() or None
        except Exception as e:
            logger.debug(f"[Ambient] Windows PowerShell inspection skipped: {e}")
        return None, None

    def find_local_chitrapat(self, directory: Path) -> Optional[Path]:
        """
        Searches directory and its parents for a project-specific .chitrapat.ods or chitrapat.ods.
        Stops searching when encountering a git boundary or user home.
        """
        try:
            curr = directory.resolve()
            home = Path.home().resolve()
            for p in [curr] + list(curr.parents):
                for fname in [".chitrapat.ods", "chitrapat.ods"]:
                    candidate = p / fname
                    if candidate.is_file():
                        return candidate
                if (p / ".git").exists() or p == home:
                    break
        except Exception as e:
            logger.debug(f"[Ambient] Local chitrapat search error: {e}")
        return None

    def find_git_root(self, directory: Path) -> Optional[Path]:
        """Returns the root directory of the git repository enclosing directory."""
        try:
            curr = directory.resolve()
            home = Path.home().resolve()
            for p in [curr] + list(curr.parents):
                if (p / ".git").exists():
                    return p
                if p == home:
                    break
        except Exception as e:
            # Filesystem permissions or unresolvable path; fall back to None
            logger.debug(f"[Ambient] Error resolving git root: {e}")
        return None

    def resolve_memory_counts(
        self, ods_path: Path, project_scope: Optional[str]
    ) -> Tuple[int, int, int]:
        """
        Inspects ODS ground truth or SQLite cache to count active open loops,
        active tasks, and beliefs for the given project scope.
        """
        open_loops_count = 0
        active_tasks_count = 0
        beliefs_count = 0

        if not ods_path.exists():
            return 0, 0, 0

        # Direct OpenYantra sheet reading (canonical ground truth)
        try:
            from openyantra.core import OpenYantra
            oy = OpenYantra(ods_path)

            # 1. Open Loops
            loops = oy.get_sheet("open_loops")
            for r in loops:
                resolved = str(r.get("Resolved?", "")).strip().lower()
                if resolved in ("yes", "true", "resolved", "1"):
                    continue
                proj = str(r.get("Related Project", "")).strip()
                if project_scope and proj and proj.lower() != project_scope.lower():
                    continue
                open_loops_count += 1

            # 2. Tasks
            tasks = oy.get_sheet("tasks")
            for r in tasks:
                status = str(r.get("Status", "")).strip().lower()
                if status in ("done", "cancelled", "completed"):
                    continue
                proj = str(r.get("Project", "")).strip()
                if project_scope and proj and proj.lower() != project_scope.lower():
                    continue
                active_tasks_count += 1

            # 3. Beliefs
            beliefs = oy.get_sheet("beliefs")
            for r in beliefs:
                superseded = str(r.get("Superseded_By", "")).strip()
                if superseded and superseded.lower() not in ("", "none", "nan"):
                    continue
                beliefs_count += 1

            return open_loops_count, active_tasks_count, beliefs_count
        except Exception as e:
            logger.debug(f"[Ambient] ODS memory count inspection failed: {e}")

        return 0, 0, 0

    def detect(self, start_path: Optional[Path] = None) -> WorkspaceContext:
        """
        Executes ambient workspace auto-detection.
        Follows priority:
        1. Frontmost editor/terminal window title & process.
        2. Enclosing Git root of start_path or explicit default path.
        3. OPENYANTRA_PROJECT env var.
        4. Global workbook fallback.
        """
        app_name, win_title = self.get_frontmost_app_and_title()
        detected_project: Optional[str] = None
        workspace_dir: Optional[Path] = None
        source = "default"

        # 1. Inspect frontmost application window title if it's an editor or terminal
        if app_name and win_title:
            norm_app = app_name.lower().replace(".exe", "")
            if any(ed in norm_app for ed in CODE_EDITORS) or any(t in norm_app for t in TERMINAL_APPS):
                extracted = extract_project_from_title(win_title, app_name)
                if extracted:
                    detected_project = extracted
                    source = f"app_title:{app_name}"

        # 2. Check environment variable override
        env_proj = os.environ.get("OPENYANTRA_PROJECT")
        if env_proj and env_proj.strip():
            detected_project = env_proj.strip()
            source = "env:OPENYANTRA_PROJECT"

        # 3. Check start_path or explicit default or cwd git root
        fallback_dir = self.default_ods_path.parent if self._has_explicit_default else Path.cwd()
        curr_dir = (start_path or fallback_dir).resolve()
        git_root = self.find_git_root(curr_dir)
        if git_root:
            workspace_dir = git_root
            if not detected_project:
                detected_project = git_root.name
                source = "git_root"
        else:
            workspace_dir = curr_dir

        if not detected_project:
            detected_project = "General"

        # 4. Resolve ODS Ground Truth: project-specific local .chitrapat.ods or default workbook
        ods_path = self.default_ods_path
        is_local = False
        if workspace_dir:
            local_ods = self.find_local_chitrapat(workspace_dir)
            if local_ods:
                ods_path = local_ods
                is_local = (local_ods != (Path.home() / "openyantra" / "chitrapat.ods"))

        # 5. Retrieve active cognitive counts (open loops, tasks, beliefs)
        loops_cnt, tasks_cnt, beliefs_cnt = self.resolve_memory_counts(
            ods_path,
            project_scope=None if detected_project == "General" else detected_project
        )

        return WorkspaceContext(
            project=detected_project,
            workspace_dir=workspace_dir,
            ods_path=ods_path,
            app_name=app_name,
            window_title=win_title,
            open_loops_count=loops_cnt,
            active_tasks_count=tasks_cnt,
            beliefs_count=beliefs_cnt,
            is_local_ods=is_local,
            source=source,
        )
