"""
desktop.py -- OpenYantra Desktop App Launcher v7.0.0
Launches OpenYantra as a native desktop application or floating HUD palette
using pywebview (WebKit/Edge WebView2) with zero Electron bloat.
Supports background daemons: Gateway Proxy (:7332), Ambient Menubar, and Soul Consolidator.
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Optional


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    """Checks if a local TCP port is already open and accepting connections."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def ensure_server_running(oy_file: str, port: int = 7331) -> subprocess.Popen | None:
    """Ensures the OpenYantra FastAPI server is active in background."""
    if is_port_open(port):
        return None

    script_dir = Path(__file__).resolve().parent
    ui_script = script_dir / "yantra_ui.py"

    proc = subprocess.Popen(
        [sys.executable, str(ui_script), "--file", oy_file, "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    # Wait up to 4 seconds for server to be ready
    for _ in range(20):
        if is_port_open(port):
            break
        time.sleep(0.2)

    return proc


def launch_desktop(
    oy_file: Optional[str] = None,
    mode: str = "hud",
    port: int = 7331,
    title: str = "OpenYantra v7.0.0",
    daemon: bool = False,
    proxy: bool = False,
    menubar: bool = False,
    provider: str = "auto",
):
    """
    Launches native desktop window (Dashboard or HUD) using pywebview or browser app mode.
    Optionally starts the background Soul-Engine daemon, Gateway Proxy, or Menubar alongside the window.
    """
    chitrapat = oy_file or os.environ.get("OPENYANTRA_FILE", str(Path.home() / "openyantra" / "chitrapat.ods"))
    ensure_server_running(chitrapat, port=port)

    if daemon:
        try:
            import threading
            from openyantra.core import OpenYantra
            from openyantra.yantra_nidra import NidraDaemon
            oy = OpenYantra(chitrapat)
            nidra_worker = NidraDaemon(
                oy,
                interval_seconds=60,
                idle_threshold_seconds=300,
                provider=provider,
                logger_func=lambda msg: print(f"  [Desktop Soul-Engine] {msg}")
            )
            resolved_p, _, _ = nidra_worker._consolidator.resolve_provider(provider)
            t = threading.Thread(target=nidra_worker.run_loop, daemon=True)
            t.start()
            print(f"  👁️ Background Soul-Engine daemon started ({resolved_p}) alongside Desktop HUD.")
        except Exception as e:
            print(f"  [Desktop Warning] Could not spawn background daemon: {e}")

    if proxy:
        try:
            import threading
            from openyantra.core import OpenYantra
            from openyantra.proxy import YantraGateway
            proxy_port = int(os.environ.get("OPENYANTRA_GATEWAY_PORT", "7332"))
            if not is_port_open(proxy_port):
                oy = OpenYantra(chitrapat)
                gateway = YantraGateway(oy, port=proxy_port)
                import uvicorn
                gw_thread = threading.Thread(
                    target=uvicorn.run,
                    args=(gateway.app,),
                    kwargs={"host": "127.0.0.1", "port": proxy_port, "log_level": "warning"},
                    daemon=True,
                )
                gw_thread.start()
                print(f"  ⚡ Background Memory Gateway Proxy active at http://127.0.0.1:{proxy_port}/v1")
        except Exception as e:
            print(f"  [Desktop Warning] Could not spawn gateway proxy: {e}")

    if menubar:
        try:
            import threading
            from openyantra.core import OpenYantra
            from openyantra.menubar import YantraMenuBar
            oy = OpenYantra(chitrapat)
            bar = YantraMenuBar(oy)
            mb_thread = threading.Thread(target=bar.run, daemon=True)
            mb_thread.start()
            print("  🪟 Ambient OS Menubar daemon started in background.")
        except Exception as e:
            print(f"  [Desktop Warning] Could not spawn ambient menubar: {e}")

    target_url = f"http://127.0.0.1:{port}/" if mode == "dashboard" else f"http://127.0.0.1:{port}/hud"

    try:
        import webview  # pywebview

        if mode == "hud":
            # Floating palette mode
            webview.create_window(
                title="OpenYantra HUD v7.0.0",
                url=target_url,
                width=660,
                height=400,
                resizable=False,
                frameless=True,
                easy_drag=True,
                on_top=True
            )
            webview.start()
        else:
            # Full dashboard mode
            webview.create_window(
                title=title,
                url=target_url,
                width=1280,
                height=840,
                resizable=True
            )
            webview.start()
    except ImportError:
        print("\n  [OpenYantra Desktop v7.0.0]")
        print("  Notice: 'pywebview' not installed. For native borderless HUD:")
        print("  Run: pip install pywebview\n")
        print(f"  Opening {mode.upper()} in your system browser at: {target_url}\n")
        webbrowser.open(target_url)


def main():
    parser = argparse.ArgumentParser(description="OpenYantra Desktop App v7.0.0")
    parser.add_argument("--file", "-f", default=str(Path.home() / "openyantra" / "chitrapat.ods"))
    parser.add_argument("--port", "-p", type=int, default=7331)
    parser.add_argument("--mode", "-m", choices=["hud", "dashboard"], default="hud", help="Desktop mode: floating 'hud' or full 'dashboard'")
    parser.add_argument("--daemon", "-d", action="store_true", help="Spawn autonomous background soul-engine consolidator with desktop window")
    parser.add_argument("--proxy", action="store_true", help="Spawn transparent memory gateway proxy on :7332 alongside desktop")
    parser.add_argument("--menubar", action="store_true", help="Spawn ambient menubar tray icon alongside desktop")
    parser.add_argument("--all", action="store_true", help="Spawn all background daemons (Soul Consolidator + Gateway Proxy + Menubar)")
    args = parser.parse_args()

    daemon = args.daemon or args.all
    proxy = args.proxy or args.all
    menubar = args.menubar or args.all

    launch_desktop(
        oy_file=args.file,
        mode=args.mode,
        port=args.port,
        daemon=daemon,
        proxy=proxy,
        menubar=menubar,
    )


if __name__ == "__main__":
    main()
