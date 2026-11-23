"""
menubar.py -- Ambient OS Menu Bar & Workspace Auto-Detection
OpenYantra v6.4.0 ("Samsthana")

Provides a native menu bar / system tray application that continuously
senses the developer's active workspace, displays open loops and tasks,
and offers one-click cognitive actions (HUD, quick capture, Nidra consolidation).
"""

from __future__ import annotations

import logging
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Callable, Optional

from openyantra.core import OpenYantra
from openyantra.workspace_detector import WorkspaceContext, WorkspaceDetector

logger = logging.getLogger("openyantra.menubar")
VERSION = "6.5.0"

# Try importing GUI tray backends gracefully
try:
    from PIL import Image, ImageDraw
    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False

try:
    import pystray
    _PYSTRAY_AVAILABLE = True
except ImportError:
    _PYSTRAY_AVAILABLE = False


def create_tray_icon_image(active_loops: int = 0) -> Any:
    """
    Generates a clean, modern 64x64 system tray icon.
    Visualizes OpenYantra's iconic Dharma wheel / Mandala motif
    with an active loop count indicator dot.
    """
    if not _PIL_AVAILABLE:
        return None

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer circle (Mandala ring)
    # Royal violet / indigo
    ring_color = (139, 92, 246, 255)
    center_color = (196, 181, 253, 255)
    badge_color = (239, 68, 68, 255) if active_loops > 0 else (16, 185, 129, 255)

    # Draw outer ring
    draw.ellipse([8, 8, size - 8, size - 8], outline=ring_color, width=4)
    # Draw inner hub
    draw.ellipse([26, 26, size - 26, size - 26], fill=center_color)

    # 4 cardinal radial spokes
    draw.line([32, 12, 32, 26], fill=ring_color, width=3)
    draw.line([32, 38, 32, 52], fill=ring_color, width=3)
    draw.line([12, 32, 26, 32], fill=ring_color, width=3)
    draw.line([38, 32, 52, 32], fill=ring_color, width=3)

    # If loops are active, render small notification dot in top-right
    if active_loops > 0:
        draw.ellipse([42, 6, 58, 22], fill=badge_color, outline=(255, 255, 255, 255), width=2)

    return img


def reveal_in_file_manager(path: Path) -> bool:
    """Reveals the given file or directory in the native OS file explorer."""
    try:
        resolved = path.resolve()
        if sys.platform == "darwin":
            subprocess.run(["open", "-R", str(resolved)], check=False)
            return True
        elif sys.platform.startswith("linux"):
            target = str(resolved.parent if resolved.is_file() else resolved)
            subprocess.run(["xdg-open", target], check=False)
            return True
        elif sys.platform == "win32":
            subprocess.run(["explorer", f"/select,{resolved}"], check=False)
            return True
    except Exception as e:
        logger.warning(f"[MenuBar] Failed to reveal path {path}: {e}")
    return False


class YantraMenuBar:
    """
    Cross-platform ambient menu bar manager for OpenYantra.
    Continuously monitors frontmost workspace and updates the system tray.
    """

    def __init__(
        self,
        default_ods_path: Optional[Path] = None,
        poll_interval: float = 3.0,
        provider: str = "auto",
        on_workspace_change: Optional[Callable[[WorkspaceContext], None]] = None,
    ):
        self.default_ods_path = default_ods_path or (Path.home() / "openyantra" / "chitrapat.ods")
        self._custom_default = default_ods_path is not None
        self.poll_interval = poll_interval
        self.provider = provider
        self.on_workspace_change = on_workspace_change

        self.detector = WorkspaceDetector(self.default_ods_path if self._custom_default else None)
        start = self.default_ods_path.parent if self._custom_default else None
        self.current_context = self.detector.detect(start_path=start)

        self._running = False
        self._watcher_thread: Optional[threading.Thread] = None
        self._tray_icon: Any = None

    def _watcher_loop(self):
        """Background polling loop that checks active workspace."""
        while self._running:
            try:
                target = self.default_ods_path.parent if self._custom_default else None
                new_ctx = self.detector.detect(start_path=target)
                changed = (
                    new_ctx.project != self.current_context.project
                    or new_ctx.open_loops_count != self.current_context.open_loops_count
                    or new_ctx.ods_path != self.current_context.ods_path
                )
                self.current_context = new_ctx

                if changed:
                    logger.info(
                        f"[Ambient] Workspace active: {new_ctx.project} "
                        f"({new_ctx.open_loops_count} loops) [{new_ctx.source}]"
                    )
                    self._update_tray_ui()
                    if self.on_workspace_change:
                        try:
                            self.on_workspace_change(new_ctx)
                        except Exception as e:
                            logger.error(f"[Ambient] Workspace change callback failed: {e}")
            except Exception as e:
                logger.debug(f"[Ambient] Watcher cycle error: {e}")

            time.sleep(self.poll_interval)

    def _update_tray_ui(self):
        """Updates the pystray icon and menu title if running."""
        if not self._tray_icon or not _PYSTRAY_AVAILABLE:
            return

        ctx = self.current_context
        # Update tooltip
        status_text = (
            f"OpenYantra: {ctx.project} "
            f"({ctx.open_loops_count} loops, {ctx.active_tasks_count} tasks)"
        )
        self._tray_icon.title = status_text

        # Update icon badge if loop count changed
        new_img = create_tray_icon_image(ctx.open_loops_count)
        if new_img:
            self._tray_icon.icon = new_img

        # Re-build menu
        self._tray_icon.menu = self._build_pystray_menu()

    def _build_pystray_menu(self) -> Any:
        """Constructs the pystray context menu."""
        if not _PYSTRAY_AVAILABLE:
            return None

        ctx = self.current_context
        loop_badge = f"{ctx.open_loops_count} open loops"
        task_badge = f"{ctx.active_tasks_count} tasks"

        menu_items = [
            pystray.MenuItem(f"☸ OpenYantra v{VERSION}", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                f"● Active: {ctx.project}",
                None,
                enabled=False
            ),
            pystray.MenuItem(
                f"   State: {loop_badge} | {task_badge}",
                None,
                enabled=False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quick Capture Note...", self._on_quick_capture),
            pystray.MenuItem("Open Desktop HUD (Cmd+Shift+Y)", self._on_open_hud),
            pystray.MenuItem("Open Web Dashboard", self._on_open_dashboard),
            pystray.MenuItem("Trigger Sleep Consolidation (Nidra)", self._on_consolidate),
            pystray.MenuItem("Reveal Chitrapat (.ods)", self._on_reveal_ods),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Rescan Workspace Now", self._on_rescan),
            pystray.MenuItem("Quit OpenYantra", self.stop),
        ]
        return pystray.Menu(*menu_items)

    def _on_quick_capture(self, icon=None, item=None):
        """Triggers quick note capture."""
        # On macOS, display native AppleScript prompt if possible
        if sys.platform == "darwin":
            script = (
                'display dialog "Capture Quick Thought / Note into OpenYantra Inbox:" '
                'default answer "" with title "OpenYantra Quick Capture" '
                'buttons {"Cancel", "Capture"} default button "Capture"\n'
                'if button returned of result is "Capture" then\n'
                '    return text returned of result\n'
                'end if'
            )
            try:
                res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
                if res.returncode == 0 and res.stdout.strip():
                    note = res.stdout.strip()
                    self._save_inbox_note(note)
                    return
            except Exception as e:
                logger.debug(f"[MenuBar] Quick capture dialog error: {e}")

        # Fallback: Open HUD palette which has full quick-capture input
        self._on_open_hud()

    def _save_inbox_note(self, text: str):
        """Appends quick capture note to current workbook Inbox."""
        if not text or not text.strip():
            return
        try:
            ods = self.current_context.ods_path or self.default_ods_path
            oy = OpenYantra(ods)
            oy.log_session(
                topics=[f"Quick Capture: {self.current_context.project}"],
                notes=text.strip(),
            )
            logger.info(f"[MenuBar] Captured note into {ods.name}: {text[:40]!r}")
            self.rescan()
        except Exception as e:
            logger.error(f"[MenuBar] Failed to save note: {e}")

    def _on_open_hud(self, icon=None, item=None):
        """Launches Desktop HUD palette or opens browser fallback."""
        ods = self.current_context.ods_path or self.default_ods_path
        try:
            from openyantra.desktop import launch_desktop
            t = threading.Thread(
                target=launch_desktop,
                kwargs={"oy_file": str(ods), "mode": "hud", "port": 7331},
                daemon=True,
            )
            t.start()
        except Exception as e:
            logger.warning(f"[MenuBar] Desktop HUD launch fallback: {e}")
            webbrowser.open("http://127.0.0.1:7331/hud")

    def _on_open_dashboard(self, icon=None, item=None):
        """Opens OpenYantra full web dashboard."""
        ods = self.current_context.ods_path or self.default_ods_path
        try:
            from openyantra.desktop import ensure_server_running
            ensure_server_running(str(ods), port=7331)
        except Exception as e:
            # Server may already be active or desktop dependencies not installed
            logger.debug(f"[MenuBar] Could not pre-start dashboard server: {e}")
        webbrowser.open("http://127.0.0.1:7331/")

    def _on_consolidate(self, icon=None, item=None):
        """Runs offline Nidra consolidation asynchronously."""
        ods = self.current_context.ods_path or self.default_ods_path
        def _run_nidra():
            try:
                from openyantra.yantra_nidra import NidraConsolidator
                oy = OpenYantra(ods)
                consolidator = NidraConsolidator(oy, provider=self.provider)
                res = consolidator.consolidate()
                logger.info(f"[MenuBar] Nidra consolidation completed: {res.get('status')}")
                self.rescan()
            except Exception as e:
                logger.error(f"[MenuBar] Consolidation failed: {e}")

        t = threading.Thread(target=_run_nidra, daemon=True)
        t.start()

    def _on_reveal_ods(self, icon=None, item=None):
        """Reveals current .chitrapat.ods file in Finder/Explorer."""
        ods = self.current_context.ods_path or self.default_ods_path
        reveal_in_file_manager(ods)

    def _on_rescan(self, icon=None, item=None):
        """Forces an immediate rescan of active workspace."""
        self.rescan()

    def rescan(self, start_path: Optional[Path] = None) -> WorkspaceContext:
        """Performs immediate detection and updates state."""
        target = start_path or (self.default_ods_path.parent if self._custom_default else None)
        ctx = self.detector.detect(start_path=target)
        self.current_context = ctx
        self._update_tray_ui()
        return ctx

    def start_watcher(self):
        """Starts the background workspace polling watcher."""
        if self._running:
            return
        self._running = True
        self._watcher_thread = threading.Thread(target=self._watcher_loop, daemon=True)
        self._watcher_thread.start()

    def run(self):
        """
        Runs the ambient menubar application.
        If GUI tray libraries (pystray + PIL) are installed and a display is available,
        runs the native system tray icon loop.
        Otherwise, runs cleanly in headless daemon mode.
        """
        self.start_watcher()

        if _PYSTRAY_AVAILABLE and _PIL_AVAILABLE:
            img = create_tray_icon_image(self.current_context.open_loops_count)
            menu = self._build_pystray_menu()
            title = f"OpenYantra: {self.current_context.project}"
            self._tray_icon = pystray.Icon("openyantra", img, title, menu)

            try:
                logger.info("[Ambient] Launching system tray menubar icon...")
                self._tray_icon.run()
                return
            except Exception as e:
                logger.warning(f"[Ambient] System tray GUI loop error, falling back to daemon: {e}")

        # Headless / daemon fallback
        logger.info("[Ambient] Running in headless ambient daemon mode (Ctrl+C to stop)...")
        try:
            while self._running:
                time.sleep(1.0)
        except KeyboardInterrupt:
            self.stop()

    def stop(self, icon=None, item=None):
        """Stops the ambient menubar and shuts down background watchers."""
        self._running = False
        if self._tray_icon and _PYSTRAY_AVAILABLE:
            try:
                self._tray_icon.stop()
            except Exception as e:
                # Icon may already be stopped or dismantled
                logger.debug(f"[MenuBar] Error stopping tray icon: {e}")
        logger.info("[Ambient] OpenYantra Ambient Menu Bar stopped.")
