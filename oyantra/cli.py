#!/usr/bin/env python3
"""
Oyantra CLI v1.0.0
Command-line interface for The Sacred Memory Machine.
"""

import argparse
import os
import sys
import subprocess
from pathlib import Path

# Setup paths so subprocesses can find the package
script_dir = Path(__file__).resolve().parent
pkg_dir = script_dir.parent
if str(pkg_dir) not in sys.path:
    sys.path.insert(0, str(pkg_dir))

from oyantra.core import Oyantra, run_bootstrap_interview, __version__
import logging as _oy_logging
_oy_log = _oy_logging.getLogger("oyantra")

def get_oy_file(args):
    if getattr(args, "file", None) and args.file != "chitrapat.ods":
        return args.file
    return os.environ.get("OYANTRA_FILE", getattr(args, "file", "chitrapat.ods"))

def print_banner():
    print(f"\n  \033[38;2;255;153;51mOyantra v{__version__} -- The Sacred Memory Machine\033[0m")
    print(f"  Inspired by Chitragupta, Hindu God of Data\n")

def check_dependencies():
    deps = {
        "odfpy": "odf",
        "pandas": "pandas",
        "scikit-learn": "sklearn",
        "faiss-cpu": "faiss",
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "webauthn": "webauthn",
        "aiosmtpd": "aiosmtpd"
    }
    missing = []
    for pkg, mod in deps.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    return missing

def stop_background_servers():
    import signal
    targets = ["yantra_ui.py", "yantra_mail.py", "cognitive_mcp.py", "telegram_bot.py"]
    stopped = []
    
    if sys.platform != "win32":
        try:
            out = subprocess.check_output(["ps", "-eo", "pid,args"], text=True)
            for line in out.splitlines():
                parts = line.strip().split(None, 1)
                if len(parts) < 2:
                    continue
                pid_str, cmdline = parts[0], parts[1]
                try:
                    pid = int(pid_str)
                except ValueError:
                    continue
                if pid == os.getpid():
                    continue
                for target in targets:
                    if target in cmdline and "python" in cmdline.lower():
                        try:
                            os.kill(pid, signal.SIGTERM)
                            stopped.append(f"{target} (PID {pid})")
                        except Exception as e:
                            print(f"Failed to stop {target} (PID {pid}): {e}")
        except Exception as e:
            print(f"Error listing processes: {e}")
    else:
        try:
            out = subprocess.check_output(["wmic", "process", "get", "processid,commandline"], text=True)
            for line in out.splitlines():
                if not line.strip() or "CommandLine" in line:
                    continue
                parts = line.strip().rsplit(None, 1)
                if len(parts) < 2:
                    continue
                cmdline, pid_str = parts[0], parts[1]
                try:
                    pid = int(pid_str)
                except ValueError:
                    continue
                if pid == os.getpid():
                    continue
                for target in targets:
                    if target in cmdline and "python" in cmdline.lower():
                        try:
                            subprocess.run(["taskkill", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            stopped.append(f"{target} (PID {pid})")
                        except Exception as e:
                            print(f"Failed to stop {target} (PID {pid}): {e}")
        except Exception:
            try:
                out = subprocess.check_output(["tasklist", "/v", "/fo", "csv"], text=True)
                import csv
                import io
                reader = csv.reader(io.StringIO(out))
                for row in reader:
                    if len(row) < 9:
                        continue
                    image_name, pid_str, window_title = row[0], row[1], row[8]
                    try:
                        pid = int(pid_str)
                    except ValueError:
                        continue
                    if pid == os.getpid():
                        continue
                    if "python" in image_name.lower():
                        for target in targets:
                            if target in window_title or target in row[6]:
                                try:
                                    subprocess.run(["taskkill", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                    stopped.append(f"{target} (PID {pid})")
                                except Exception:
                                    _oy_log.debug("ignored error", exc_info=True)
            except Exception as e:
                print(f"Error listing processes: {e}")

    if stopped:
        print("Stopped background services:")
        for item in stopped:
            print(f"- {item}")
    else:
        print("No running Oyantra background services found.")

def main():
    parser = argparse.ArgumentParser(description="Oyantra CLI", usage="yantra <command> [options]")
    parser.add_argument("--file", default="chitrapat.ods", help="Path to Chitrapat ODS file")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Setup
    subparsers.add_parser("bootstrap", help="12-question interview to create a new Chitrapat")
    subparsers.add_parser("doctor", help="System check: Python, packages, port, ODS integrity")
    
    # Daily use
    subparsers.add_parser("morning", help="Daily brief")
    ui_parser = subparsers.add_parser("ui", help="Browser dashboard")
    ui_parser.add_argument("--port", type=int, default=7331, help="Port to run UI on")
    context_parser = subparsers.add_parser("context", help="Copy full context to clipboard")
    context_parser.add_argument("--project", "-p", default=None, help="Scope context to specific workspace/project")
    inbox_parser = subparsers.add_parser("inbox", help="Quick capture to Inbox")
    inbox_parser.add_argument("text", nargs="+", help="Text to save to inbox")
    subparsers.add_parser("digest", help="Daily summary")
    subparsers.add_parser("stats", help="Memory growth analytics")
    
    # Memory management
    subparsers.add_parser("health", help="Stats overview")
    route_parser = subparsers.add_parser("route", help="Auto-route Inbox items or zero-retention prompt routing")
    route_parser.add_argument("prompt", nargs="?", default=None, help="Optional natural-language prompt to route to memory subspace centroids")
    route_parser.add_argument("--top-k", "-k", type=int, default=2, help="Number of top sheet subspaces to return")
    subparsers.add_parser("loops", help="List all unresolved Open Loops")
    subparsers.add_parser("diff", help="Belief contradiction check")
    subparsers.add_parser("ttl", help="Check expired Open Loops")
    subparsers.add_parser("sync", help="Import ODS edits back into SQLite")
    subparsers.add_parser("corrections", help="List and apply pending agent corrections")
    
    # Mobile / Integrations
    subparsers.add_parser("telegram", help="Telegram bot")
    subparsers.add_parser("shortcut", help="iOS Shortcut server")
    mail_parser = subparsers.add_parser("mail", help="Email-to-Inbox SMTP")
    mail_parser.add_argument("--port", type=int, default=2525, help="SMTP port")
    subparsers.add_parser("schedule", help="Schedule daily digest")
    
    # MCP
    mcp_parser = subparsers.add_parser("mcp", help="Start or configure MCP JSON-RPC server")
    mcp_parser.add_argument("subcommand", nargs="?", default="serve", choices=["serve", "setup"], help="Subcommand: serve (default) or setup")
    mcp_parser.add_argument("--client", choices=["all", "claude", "cursor", "windsurf", "claude_code", "opencode"], default="all", help="Target client for setup")
    mcp_parser.add_argument("--with-skill", action="store_true", help="Also install the Oyantra Agent Skill (SKILL.md)")

    # Nidra / Sleep Consolidation (v6.0)
    dream_parser = subparsers.add_parser("dream", aliases=["consolidate", "nidra"], help="Autonomous Sleep & Memory Consolidation (Nidra)")
    dream_parser.add_argument("--dry-run", action="store_true", help="Simulate consolidation without committing changes")
    dream_parser.add_argument("--provider", choices=["auto", "apple-fm", "ollama", "heuristic"], default="auto", help="Consolidation engine provider (default: auto; uses Apple Foundation Model on macOS, Ollama, or heuristic)")
    dream_parser.add_argument("--watch", "--daemon", "-d", dest="watch", action="store_true", help="Run as autonomous background soul-engine daemon")
    dream_parser.add_argument("--interval", type=int, default=60, help="Daemon check interval in seconds (default: 60)")
    dream_parser.add_argument("--idle-mins", type=int, default=15, help="Idle quiet period in minutes before consolidation triggers (default: 15)")

    # Obsidian Vault (v6.0)
    vault_parser = subparsers.add_parser("vault", help="Bi-directional Obsidian Markdown Vault Sync")
    vault_parser.add_argument("action", choices=["export", "import", "sync", "watch"], help="Vault action: export, import, sync, or watch")
    vault_parser.add_argument("path", nargs="?", default="~/oyantra_vault", help="Vault directory path")
    vault_parser.add_argument("--interval", type=float, default=2.0, help="Polling interval in seconds for watch mode")

    # Desktop App & HUD (v1.0.0 / v6.1.0)
    desktop_parser = subparsers.add_parser("desktop", aliases=["app", "hud"], help="Launch native Desktop App or floating HUD palette")
    desktop_parser.add_argument("--mode", "-m", choices=["hud", "dashboard"], default="hud", help="Desktop window mode: floating 'hud' or full 'dashboard'")
    desktop_parser.add_argument("--port", "-p", type=int, default=7331, help="Local server port")
    desktop_parser.add_argument("--daemon", "-d", action="store_true", help="Spawn autonomous background soul-engine consolidator with desktop window")
    desktop_parser.add_argument("--provider", choices=["auto", "apple-fm", "ollama", "heuristic"], default="auto", help="Soul-engine provider when running with --daemon")

    # Git Hook Auto-Ingest (v6.1.0)
    hook_parser = subparsers.add_parser("hook", help="Git post-commit auto-ingest hook")
    hook_parser.add_argument("action", choices=["install", "run"], help="Action: install (in target repo) or run (execute post-commit ingest)")
    hook_parser.add_argument("repo", nargs="?", default=".", help="Repository path")

    # Terminal TUI (v6.1.0)
    subparsers.add_parser("tui", help="Launch Cyberpunk Terminal TUI Dashboard")

    # Transparent Memory Gateway Proxy (v6.3.0)
    proxy_parser = subparsers.add_parser("proxy", aliases=["gateway"], help="Start Transparent Local Memory Gateway (:7332)")
    proxy_parser.add_argument("--port", "-p", type=int, default=7332, help="Gateway port (default: 7332)")
    proxy_parser.add_argument("--host", default="127.0.0.1", help="Gateway host binding (default: 127.0.0.1)")
    proxy_parser.add_argument("--upstream", "-u", default=None, help="Upstream LLM base URL (default: https://api.openai.com/v1 or OYANTRA_UPSTREAM_URL)")
    proxy_parser.add_argument("--budget", "-b", type=int, default=512, help="Default token budget for memory injection (default: 512)")
    proxy_parser.add_argument("--no-harvest", action="store_true", help="Disable passive decision harvesting")

    # Ambient OS Menu Bar & Workspace Detection (v6.4.0)
    menubar_parser = subparsers.add_parser("menubar", aliases=["ambient", "tray"], help="Start Ambient OS Menu Bar & Workspace Tracker")
    menubar_parser.add_argument("--interval", "-i", type=float, default=3.0, help="Workspace polling interval in seconds (default: 3.0)")
    menubar_parser.add_argument("--provider", default="auto", help="AI provider for sleep consolidation (auto, afm, ollama, heuristic)")
    menubar_parser.add_argument("--once", "--test", action="store_true", help="Perform one workspace detection cycle and display result")
    menubar_parser.add_argument("--daemon", action="store_true", help="Force headless daemon mode without GUI tray")

    # Code-Level Semantic Anchoring (v6.5.0)
    anchor_parser = subparsers.add_parser("anchor", aliases=["anchors"], help="Code-level semantic anchoring (@yantra AST linking)")
    anchor_subparsers = anchor_parser.add_subparsers(dest="anchor_action")

    # yantra anchor scan
    scan_p = anchor_subparsers.add_parser("scan", help="Scan codebase for @yantra directives")
    scan_p.add_argument("path", nargs="?", default=".", help="Target directory to scan (default: .)")
    scan_p.add_argument("--json", action="store_true", help="Output report as JSON")

    # yantra anchor trace
    trace_p = anchor_subparsers.add_parser("trace", help="Trace memory provenance for a symbol, topic, or file")
    trace_p.add_argument("query", help="Symbol name, topic, or file path to trace")
    trace_p.add_argument("--path", default=".", help="Target directory to scan")

    # yantra anchor check
    check_p = anchor_subparsers.add_parser("check", help="Verify integrity of codebase anchors against Chitrapat")
    check_p.add_argument("path", nargs="?", default=".", help="Target directory to scan")
    check_p.add_argument("--strict", action="store_true", help="Fail if any orphan or stale anchor is detected")

    # Counterfactual Dreaming & Cognitive Drift Engine (v6.6.0)
    drift_parser = subparsers.add_parser("drift", aliases=["vichara"], help="Cognitive drift & contradiction matrix (Nidra-Vichara)")
    drift_subparsers = drift_parser.add_subparsers(dest="drift_action")

    # yantra drift scan
    dscan_p = drift_subparsers.add_parser("scan", help="Scan for memory contradictions and architectural drift")
    dscan_p.add_argument("path", nargs="?", default=".", help="Codebase directory for anchor scanning (default: .)")
    dscan_p.add_argument("--sessions", type=int, default=30, help="Number of recent sessions to evaluate (default: 30)")
    dscan_p.add_argument("--json", action="store_true", help="Output report as JSON")
    dscan_p.add_argument("--strict", action="store_true", help="Fail with non-zero exit code if any contradiction is detected")
    dscan_p.add_argument("--provider", default="auto", help="Simulation provider (auto, afm, ollama, heuristic)")

    # yantra resolve
    resolve_parser = subparsers.add_parser("resolve", help="Interactive contradiction and cognitive drift resolver")
    resolve_parser.add_argument("--auto", action="store_true", help="Automatically resolve contradictions using default heuristics")
    resolve_parser.add_argument("--action", choices=["supersede", "revert", "quarantine", "dismiss"], help="Apply batch action to all detected contradictions")
    resolve_parser.add_argument("--sessions", type=int, default=30, help="Number of recent sessions to evaluate (default: 30)")
    
    # Git-Native Team Memory Mesh & Soul Matrix (v1.0.0)
    mesh_parser = subparsers.add_parser("mesh", aliases=["mandala"], help="Git-Native Team Memory Mesh & Swarm Partitioning")
    mesh_sub = mesh_parser.add_subparsers(dest="mesh_action")

    # yantra mesh push
    mpush_p = mesh_sub.add_parser("push", help="Export memory to .oyantra/mesh/ and commit to Git")
    mpush_p.add_argument("--message", "-m", default=None, help="Optional git commit message")
    mpush_p.add_argument("--json", action="store_true", help="Output report as JSON")

    # yantra mesh pull
    mpull_p = mesh_sub.add_parser("pull", help="Pull .oyantra/mesh/ records and reconcile with Chitrapat")
    mpull_p.add_argument("--json", action="store_true", help="Output report as JSON")

    # yantra mesh sync
    msync_p = mesh_sub.add_parser("sync", help="Bi-directional team mesh sync (pull then push)")
    msync_p.add_argument("--message", "-m", default=None, help="Optional git commit message")
    msync_p.add_argument("--json", action="store_true", help="Output report as JSON")

    # yantra mesh soul
    msoul_p = mesh_sub.add_parser("soul", help="Manage subagent Soul Matrix (roles & namespace partitioning)")
    msoul_p.add_argument("--list", action="store_true", help="List all available soul personas and metrics")
    msoul_p.add_argument("--switch", "-s", metavar="ROLE", default=None, help="Switch active soul persona (architect, coder, tester, security, devops)")
    msoul_p.add_argument("--current", action="store_true", help="Print active soul persona")
    msoul_p.add_argument("--context", action="store_true", help="Print role-scoped working context (tasks & loops)")
    msoul_p.add_argument("--json", action="store_true", help="Output soul matrix as JSON")

    # Top-level convenient aliases
    push_p = subparsers.add_parser("push", help="Export memory to .oyantra/mesh/ and commit to Git (alias for 'yantra mesh push')")
    push_p.add_argument("--message", "-m", default=None, help="Optional git commit message")
    push_p.add_argument("--json", action="store_true", help="Output report as JSON")

    pull_p = subparsers.add_parser("pull", help="Pull .oyantra/mesh/ records and reconcile (alias for 'yantra mesh pull')")
    pull_p.add_argument("--json", action="store_true", help="Output report as JSON")

    soul_p = subparsers.add_parser("soul", help="Manage subagent Soul Matrix (alias for 'yantra mesh soul')")
    soul_p.add_argument("--list", action="store_true", help="List all available soul personas and metrics")
    soul_p.add_argument("--switch", "-s", metavar="ROLE", default=None, help="Switch active soul persona")
    soul_p.add_argument("--current", action="store_true", help="Print active soul persona")
    soul_p.add_argument("--context", action="store_true", help="Print role-scoped working context")
    soul_p.add_argument("--json", action="store_true", help="Output soul matrix as JSON")

    # Maintenance
    subparsers.add_parser("integrity", help="Verify SHA-256 signatures")
    subparsers.add_parser("archive", help="Rotate old session logs")
    subparsers.add_parser("migrate", help="Upgrade older Chitrapat")
    subparsers.add_parser("security", help="Full Chitrapat security audit")
    subparsers.add_parser("open", help="Open Chitrapat in LibreOffice")
    subparsers.add_parser("version", help="Show version")
    subparsers.add_parser("stop", aliases=["kill"], help="Stop running background servers")

    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)

    oy_file = get_oy_file(args)

    if args.command == "version":
        print(f"Oyantra v{__version__}")
        sys.exit(0)
        
    if args.command == "bootstrap":
        print_banner()
        run_bootstrap_interview(oy_file)
        sys.exit(0)

    if args.command == "doctor":
        print_banner()
        print("[*] Running system checks...")
        print(f"[-] Python version: {sys.version.split()[0]}")
        missing = check_dependencies()
        if missing:
            print(f"[!] Missing packages: {', '.join(missing)}")
            print(f"    Run: pip install {' '.join(missing)}")
        else:
            print("[+] All Python dependencies installed")
        
        if os.path.exists(oy_file):
            print(f"[+] Found Chitrapat at: {oy_file}")
            try:
                Oyantra(oy_file)
                print("[+] Database integrity OK")
            except Exception as e:
                print(f"[!] Database error: {e}")
        else:
            print(f"[!] Chitrapat not found at: {oy_file}")
            print("    Run 'yantra bootstrap' to create one")
        sys.exit(0)

    # All commands below here need a valid chitrapat (except offline / setup / soul commands)
    if not os.path.exists(oy_file) and args.command not in [
        "ui", "mcp", "mail", "shortcut", "telegram", "stop", "kill", "desktop", "app", "hud", "version", "soul"
    ]:
        print(f"Error: Could not find {oy_file}. Run 'yantra bootstrap' first.")
        sys.exit(1)

    oy = Oyantra(oy_file) if (args.command in [
        "health", "inbox", "stats", "route", "loops", "diff", "ttl", 
        "sync", "corrections", "integrity", "archive", "dream", "consolidate", "nidra", "vault",
        "hook", "tui", "drift", "vichara", "resolve", "mesh", "mandala", "push", "pull", "soul"
    ] and os.path.exists(oy_file)) else None

    # Routing commands
    if args.command == "health":
        h = oy.health_check()
        print(f"\n  Oyantra Health Status: {h.get('status', 'unknown').upper()}")
        print(f"  Chitrapat Size: {h.get('chitrapat_size_kb', 0)} KB")
        print(f"  Chitragupta: {'Alive' if h.get('chitragupta_alive') else 'Inactive'}")
        print(f"  VidyaKosha: {h.get('vidyakosha', 'not installed')}")
        print(f"  Open Loops: {h.get('open_loops', 0)}")
        print(f"  Inbox Pending: {h.get('inbox_pending', 0)}")
        print(f"  Corrections Pending: {h.get('corrections_pending', 0)}")
        print(f"  Stale Projects (>30d): {h.get('stale_projects', 0)}")
        if h.get("rows"):
            print("\n  Sheet Row Counts:")
            for s, count in h["rows"].items():
                print(f"    - {s}: {count} rows")
        print()
    elif args.command == "inbox":
        text = " ".join(args.text)
        oy.inbox(text)
        print(f"[\033[38;2;255;153;51mINBOX\033[0m] Saved: {text}")
    elif args.command == "stats":
        s = oy.stats() if hasattr(oy, "stats") else oy.health_check()
        print(f"\n--- Oyantra Memory Statistics ---")
        print(f"Total Rows: {s.get('total_rows', 0)}")
        print(f"Open Loops: {s.get('open_loops_total', 0)} (Resolution Rate: {s.get('loop_resolution_rate', 0)}%)")
        print(f"High Importance Items: {s.get('high_importance_items', 0)}")
        print(f"Chitrapat Size: {s.get('chitrapat_size_kb', 0)} KB")
        if s.get("sheet_counts"):
            print("\nRow Counts by Sheet:")
            for sheet, count in s["sheet_counts"].items():
                print(f"  - {sheet}: {count}")
        print()
    elif args.command == "route":
        if getattr(args, "prompt", None):
            import time
            t0 = time.perf_counter()
            routes = oy.route(args.prompt, top_k=getattr(args, "top_k", 2))
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            print(f"\n--- Zero-Retention Memory Routing ({elapsed_ms:.2f}ms) ---")
            print(f"Prompt: \"{args.prompt}\"")
            if not routes:
                print("No active centroids matched (run `yantra health` or sync index).")
            else:
                print("Active Subspaces:")
                for i, r in enumerate(routes, 1):
                    print(f"  {i}. {r['sheet']} (similarity: {r['score']:.4f})")
            print()
        else:
            decisions = oy.route_inbox()
            if not decisions:
                print("\n[+] No unrouted inbox items found.")
            else:
                print(f"\n--- Routed {len(decisions)} Inbox Items ---")
                for d in decisions:
                    print(f"- '{d.get('content')}' -> {d.get('target', 'Unclassified')}")
    elif args.command == "loops":
        loops = oy.get_sheet("open_loops")
        open_loops = [r for r in loops if r.get("Resolved?") != "Yes"]
        print(f"\n--- Open Loops ({len(open_loops)}) ---")
        for loop in open_loops:
            topic = loop.get("Topic") or loop.get("Description") or "Untitled"
            prio = loop.get("Priority", "Medium")
            ctx = loop.get("Context / What's Unresolved", "")
            print(f"[{prio}] {topic}" + (f" - {ctx}" if ctx else ""))
    elif args.command == "diff":
        diffs = oy.diff_beliefs()
        if not diffs:
            print("\n[+] No belief or identity contradictions detected.")
        else:
            print(f"\n--- Belief Contradictions Detected ({len(diffs)}) ---")
            for d in diffs:
                print(f"- Topic '{d.get('topic')}': {d.get('positions')}")
    elif args.command == "ttl":
        expired = oy.check_anishtha_ttl()
        if not expired:
            print("\n[+] No expired open loops.")
        else:
            print(f"\n--- Expired Open Loops ({len(expired)}) ---")
            for item in expired:
                print(f"- {item.get('message', item)}")
    elif args.command == "sync":
        res = oy.sync_from_ods()
        print(f"[+] Sync complete: {res.get('status', 'OK')}")
    elif args.command == "corrections":
        corrections = oy.get_sheet("corrections")
        pending = [r for r in corrections if r.get("Status") == "Pending"]
        if not pending:
            print("\n[+] No pending corrections.")
        else:
            print(f"\n--- Pending Corrections ({len(pending)}) ---")
            for c in pending:
                sheet = c.get('Sheet', '')
                field = c.get('Field', '')
                old_v = c.get('Old Value', '')
                new_v = c.get('Proposed Value', '')
                reason = c.get('Reason', '')
                print(f"- [{sheet}] {field}: '{old_v}' -> '{new_v}' ({reason})")
    elif args.command == "integrity":
        res = oy.verify_ledger_integrity()
        print("\n--- Ledger Integrity Audit ---")
        print(f"Total entries: {res.get('total', 0)}")
        print(f"Valid SHA-256 signatures: {res.get('valid', 0)}")
        if res.get('invalid'):
            print(f"Invalid signatures: {len(res['invalid'])}")
        if res.get('missing'):
            print(f"Missing signatures: {len(res['missing'])}")
        print(f"Status: {res.get('status', 'OK')}\n")
    elif args.command == "archive":
        res = oy.archive_sessions()
        print(f"[+] Archive complete: status={res.get('status', 'OK')}, archived={res.get('archived', 0)} sessions")
        
    # Subprocess commands
    elif args.command == "ui":
        script = script_dir / "yantra_ui.py"
        cmd = [sys.executable, "-u", str(script), "--file", oy_file, "--port", str(args.port)]
        subprocess.run(cmd)
    elif args.command == "morning":
        script = script_dir / "yantra_morning.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "context":
        script = script_dir / "yantra_context.py"
        cmd = [sys.executable, str(script), "--file", oy_file]
        if getattr(args, "project", None):
            cmd.extend(["--project", args.project])
        subprocess.run(cmd)
    elif args.command == "digest":
        script = script_dir / "yantra_digest.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "telegram":
        script = script_dir / "telegram_bot.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "shortcut":
        script = script_dir / "ios_shortcut.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "mail":
        script = script_dir / "yantra_mail.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file, "--port", str(args.port)])
    elif args.command == "migrate":
        script = script_dir / "yantra_migrate.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "security":
        script = script_dir / "yantra_security.py"
        subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command == "mcp":
        if getattr(args, "subcommand", "serve") == "setup":
            from oyantra.mcp_setup import auto_setup_clients, install_agent_skill
            results = auto_setup_clients(client_filter=args.client, oy_file=oy_file)
            print("\n  🚀 Oyantra MCP Client Configuration:")
            for r in results:
                print(f"     • {r['client'].capitalize()}: {r['status']} at {r['config_path']}")
            if getattr(args, "with_skill", False):
                sk = install_agent_skill()
                print(f"     • Agent Skill: {sk['status']} at {sk['skill_path']}")
            print("\n  Restart your MCP client to start using Oyantra memory tools!\n")
        else:
            script = script_dir / "cognitive_mcp.py"
            subprocess.run([sys.executable, str(script), "--file", oy_file])
    elif args.command in ["dream", "consolidate", "nidra"]:
        dry_run = getattr(args, "dry_run", False)
        provider = getattr(args, "provider", "auto")
        if getattr(args, "watch", False):
            from oyantra.yantra_nidra import NidraDaemon
            idle_sec = getattr(args, "idle_mins", 15) * 60
            interval_sec = getattr(args, "interval", 60)
            daemon = NidraDaemon(
                oy,
                interval_seconds=interval_sec,
                idle_threshold_seconds=idle_sec,
                provider=provider,
                dry_run=dry_run
            )
            print(f"\n  👁️ Oyantra Soul-Engine Daemon active (polling every {interval_sec}s, idle trigger: {idle_sec // 60}m)")
            print("     Press Ctrl+C to stop.")
            daemon.run_loop()
        else:
            from oyantra.yantra_nidra import NidraConsolidator
            nidra = NidraConsolidator(oy)
            print(f"\n  🌙 Running Nidra Memory Consolidation (dry_run={dry_run}, provider={provider})...")
            report = nidra.consolidate(dry_run=dry_run, provider=provider)
            print(f"  ✨ Consolidation Complete ({report['provider_used']}):")
            if report.get("license_notice"):
                print(f"     💡 Tip: {report['license_notice']}")
            print(f"     • Sessions Clustered: {report['sessions_clustered']}")
            print(f"     • Active Projects: {', '.join(report['projects_active']) or 'None'}")
            print(f"     • Open Loops Resolved: {len(report['loops_resolved'])}")
            for l in report["loops_resolved"]:
                print(f"       - {l['topic']} ({l['reason']})")
            print(f"     • Promoted Preferences: {len(report['promoted_preferences'])}")
            for p in report["promoted_preferences"]:
                print(f"       - {p['Belief / Principle']}")
            if report.get("drift_report"):
                dr = report["drift_report"]
                print(f"     • Cognitive Drift Score: {dr.get('drift_score', 0.0):.2f}")
                contras = dr.get("contradictions", [])
                if contras:
                    print(f"     ⚠️  {len(contras)} Cognitive Contradiction(s) Detected:")
                    for c in contras[:3]:
                        print(f"       - [{c.get('severity', 'MED')}] {c.get('source_identifier', '')} vs {c.get('target_identifier', '')}: {c.get('explanation', '')[:65]}")
                    print("     💡 Run 'yantra resolve' to reconcile contradictions.")
            print(f"\n  Executive Digest:\n     {report['summary']}\n")
    elif args.command == "vault":
        from oyantra.yantra_vault import VaultSync
        v_dir = getattr(args, "path", "~/oyantra_vault")
        sync = VaultSync(oy, v_dir)
        action = getattr(args, "action", "export")
        if action == "export":
            res = sync.export_vault()
            print(f"\n  📓 Obsidian Vault Exported: {res['vault_dir']}")
            print(f"     • Total files exported: {res['files_exported']}\n")
        elif action == "import":
            res = sync.import_vault()
            print(f"\n  📥 Obsidian Vault Imported: {res['vault_dir']}")
            print(f"     • Loops resolved: {len(res['loops_resolved'])}")
            for l in res["loops_resolved"]:
                print(f"       - Resolved: {l}")
            print(f"     • New loops created: {len(res['new_loops_created'])}")
            for l in res["new_loops_created"]:
                print(f"       - Created: {l}")
            print(f"     • Inbox notes imported: {len(res['inbox_items_imported'])}\n")
        elif action == "sync":
            res_imp = sync.import_vault()
            res_exp = sync.export_vault()
            print(f"\n  🔄 Obsidian Vault Synced: {sync.vault_dir}")
            print(f"     • Loops resolved from Obsidian: {len(res_imp['loops_resolved'])}")
            print(f"     • Total files re-exported: {res_exp['files_exported']}\n")
        elif action == "watch":
            interval = getattr(args, "interval", 2.0)
            print(f"\n  👁️ Watching Obsidian Vault: {sync.vault_dir} (every {interval}s)")
            print("     Press Ctrl+C to stop.")
            res_watch = sync.watch_vault(interval_seconds=interval)
            print(f"\n  🛑 Vault Watch Stopped ({res_watch['sync_cycles']} sync cycles)\n")
    elif args.command in ["desktop", "app", "hud"]:
        from oyantra.desktop import launch_desktop
        mode = "hud" if args.command == "hud" else getattr(args, "mode", "hud")
        port = getattr(args, "port", 7331)
        daemon = getattr(args, "daemon", False)
        provider = getattr(args, "provider", "auto")
        launch_desktop(oy_file=oy_file, mode=mode, port=port, daemon=daemon, provider=provider)
    elif args.command == "hook":
        from oyantra.yantra_git import install_git_hook, ingest_last_commit
        action = getattr(args, "action", "run")
        repo = getattr(args, "repo", ".")
        if action == "install":
            res = install_git_hook(repo)
            if res.get("status") == "success":
                print(f"\n  ✓ Git post-commit auto-ingest hook installed at:")
                print(f"    {res['hook_path']}\n")
            else:
                print(f"\n  [!] Could not install git hook: {res.get('message')}\n")
        elif action == "run":
            res = ingest_last_commit(repo, oy=oy)
            if res.get("status") == "ingested":
                print(f"\n  ✓ Ingested git commit [{res['commit']}] ({res['subject']}) into Session Log.\n")
            else:
                print(f"\n  Notice: {res.get('message', 'No commit ingested')}\n")
    elif args.command == "tui":
        from oyantra.yantra_tui import run_tui
        run_tui(oy)
    elif args.command in ["proxy", "gateway"]:
        from oyantra.proxy import YantraGateway
        port = getattr(args, "port", 7332)
        host = getattr(args, "host", "127.0.0.1")
        upstream = getattr(args, "upstream", None)
        budget = getattr(args, "budget", 512)
        no_harvest = getattr(args, "no_harvest", False)

        gw = YantraGateway(
            oy,
            upstream_url=upstream,
            default_budget=budget,
            enable_harvesting=not no_harvest,
            host=host,
            port=port
        )
        print(f"\n{'='*55}")
        print(f"  ⚡ Oyantra Memory Gateway v{gw.app.version}")
        print(f"{'='*55}")
        print(f"  Endpoint:     http://{host}:{port}/v1")
        print(f"  Upstream:     {gw.upstream_url}")
        print(f"  Memory Store: {oy_file}")
        print(f"  Budget:       {budget} tokens")
        print(f"  Harvesting:   {'Enabled' if not no_harvest else 'Disabled'}")
        print(f"\n  Configure your AI client (Cursor / Claude Code / Cline / Aider):")
        print(f"  Base URL:     http://{host}:{port}/v1\n")
        gw.run()
    elif args.command in ["menubar", "ambient", "tray"]:
        from oyantra.menubar import YantraMenuBar
        interval = getattr(args, "interval", 3.0)
        provider = getattr(args, "provider", "auto")
        once = getattr(args, "once", False)
        force_daemon = getattr(args, "daemon", False)

        menubar_app = YantraMenuBar(
            default_ods_path=Path(oy_file) if oy_file else None,
            poll_interval=interval,
            provider=provider,
        )

        if once:
            ctx = menubar_app.rescan()
            print(f"\n{'='*55}")
            print("  ☸ Oyantra Ambient Workspace Detection")
            print(f"{'='*55}")
            print(f"  Active Project:   {ctx.project}")
            print(f"  Frontmost App:    {ctx.app_name or 'Unknown'}")
            print(f"  Window Title:     {ctx.window_title or 'None'}")
            print(f"  Workspace Root:   {ctx.workspace_dir or 'None'}")
            print(f"  Workbook (.ods):  {ctx.ods_path} ({'Local ground truth' if ctx.is_local_ods else 'Global ground truth'})")
            print(f"  Open Loops:       {ctx.open_loops_count}")
            print(f"  Active Tasks:     {ctx.active_tasks_count}")
            print(f"  Beliefs Count:    {ctx.beliefs_count}")
            print(f"  Detection Source: {ctx.source}\n")
            sys.exit(0)

        if force_daemon:
            print(f"\n  ☸ Starting Oyantra Ambient Watcher Daemon (interval: {interval}s)...")
            menubar_app.start_watcher()
            try:
                while True:
                    time.sleep(1.0)
            except KeyboardInterrupt:
                menubar_app.stop()
        else:
            menubar_app.run()
    elif args.command in ["anchor", "anchors"]:
        from oyantra.yantra_anchors import AnchorScanner, AnchorLinker
        import json

        action = getattr(args, "anchor_action", None) or "scan"
        target_path = Path(getattr(args, "path", ".")).resolve()
        as_json = getattr(args, "json", False)

        oy = Oyantra(oy_file)
        scanner = AnchorScanner(target_path)
        raw_report = scanner.scan()
        linker = AnchorLinker(oy)
        report = linker.link_report(raw_report)

        if action == "scan":
            if as_json:
                print(json.dumps(report.to_dict(), indent=2))
                sys.exit(0)

            print(f"\n{'='*75}")
            print(f"  ☸ Oyantra Code-Level Semantic Anchoring (@yantra)")
            print(f"{'='*75}")
            print(f"  Scanned: {report.scanned_files} files, {report.scanned_lines} lines | Total Anchors: {len(report.anchors)}")
            print(f"  Status:  {report.linked_count} Linked | {report.orphan_count} Orphan | {report.superseded_count} Superseded | {report.resolved_count} Stale/Resolved\n")

            if not report.anchors:
                print("  No @yantra directives found in scanned files.")
                print("  Tip: Annotate your functions with '# @yantra:belief[<topic>]' or '// @yantra:loop[<topic>]'.\n")
                sys.exit(0)

            print(f"  {'Location':<34} {'Symbol':<20} {'Kind':<9} {'Identifier':<22} {'Status'}")
            print(f"  {'-'*34} {'-'*20} {'-'*9} {'-'*22} {'-'*10}")
            for a in report.anchors:
                try:
                    rel = str(a.file_path.relative_to(target_path))
                except Exception:
                    rel = a.file_path.name
                loc = f"{rel}:{a.line_number}"
                sym = a.symbol_name or "-"
                stat = a.status.upper()
                print(f"  {loc:<34.34} {sym:<20.20} {a.kind:<9} {a.identifier:<22.22} {stat}")
            print()
            sys.exit(0)

        elif action == "trace":
            query = getattr(args, "query", "")
            matches = linker.trace_symbol(query, report=report)
            print(f"\n{'='*75}")
            print(f"  ☸ Oyantra Anchor Trace: '{query}'")
            print(f"{'='*75}")
            if not matches:
                print(f"  No code anchors or symbols found matching '{query}'.\n")
                sys.exit(0)

            for a in matches:
                try:
                    rel = str(a.file_path.relative_to(target_path))
                except Exception:
                    rel = a.file_path.name
                print(f"\n  • Location:   {rel}:{a.line_number}")
                print(f"    Symbol:     {a.symbol_name or 'None'}")
                print(f"    Directive:  @yantra:{a.kind}({a.identifier})")
                print(f"    Status:     {a.status.upper()}")
                print(f"    Provenance: {a.context_notes}")
                if a.matched_row:
                    print(f"    Chitrapat:  {a.matched_row}")
            print()
            sys.exit(0)

        elif action == "check":
            strict = getattr(args, "strict", False)
            is_healthy, warnings = linker.check_health(report)

            print(f"\n{'='*75}")
            print(f"  ☸ Oyantra Anchor Integrity Audit")
            print(f"{'='*75}")
            print(f"  Scanned {report.scanned_files} files, found {len(report.anchors)} anchors.\n")

            if is_healthy:
                print("  ✅ All code anchors are verified and cleanly linked to living Chitrapat memory!\n")
                sys.exit(0)
            else:
                print(f"  Found {len(warnings)} anchor warning(s):\n")
                for w in warnings:
                    print(f"    {w}")
                print()
                if strict:
                    sys.exit(1)
                sys.exit(0)
    elif args.command in ["drift", "vichara"]:
        from oyantra.yantra_drift import DriftEngine
        import json

        target_path = Path(getattr(args, "path", ".")).resolve()
        as_json = getattr(args, "json", False)
        strict = getattr(args, "strict", False)
        sessions_cnt = getattr(args, "sessions", 30)
        provider = getattr(args, "provider", "auto")

        oy = Oyantra(oy_file)
        engine = DriftEngine(oy, provider=provider)
        report = engine.analyze(
            recent_sessions_count=sessions_cnt,
            include_tasks=True,
            include_anchors=True,
            anchor_root=target_path
        )

        if as_json:
            print(json.dumps(report.to_dict(), indent=2))
            if strict and report.contradictions:
                sys.exit(1)
            sys.exit(0)

        print(f"\n{'='*75}")
        print(f"  ☸ Oyantra Cognitive Drift & Contradiction Matrix (Nidra-Vichara)")
        print(f"{'='*75}")
        print(f"  Scanned: {report.scanned_beliefs} Beliefs | {report.scanned_decisions} Decisions | {report.scanned_tasks} Tasks | {report.scanned_anchors} Anchors")
        print(f"  Drift Score: {report.drift_score:.2f} ({'Optimal Alignment' if report.drift_score < 0.25 else 'Moderate Drift' if report.drift_score < 0.60 else 'Critical Contradiction'})\n")

        if not report.contradictions:
            print("  ✅ No cognitive contradictions or architectural drift detected.")
            print("  Ground truth memory and recent decisions are in harmony.\n")
            sys.exit(0)

        print(f"  Found {len(report.contradictions)} Contradiction(s):\n")
        for idx, c in enumerate(report.contradictions, 1):
            sev_badge = f"[{c.severity}]"
            print(f"  {idx}. {sev_badge} {c.contradiction_type}: {c.source_type.capitalize()} '{c.source_identifier}' vs {c.target_type} '{c.target_identifier}'")
            print(f"     Explanation:    {c.explanation}")
            print(f"     Counterfactual: {c.counterfactual_simulation}")
            if c.proposed_resolutions:
                opts = " | ".join(r.get("label", r.get("action")) for r in c.proposed_resolutions)
                print(f"     Resolutions:    {opts}")
            print()

        print("  Recommendations:")
        for r in report.actionable_recommendations:
            print(f"    • {r}")
        print("\n  💡 Run `yantra resolve` to reconcile contradictions interactively.\n")

        if strict and report.contradictions:
            sys.exit(1)
        sys.exit(0)

    elif args.command == "resolve":
        from oyantra.yantra_drift import DriftEngine

        auto_mode = getattr(args, "auto", False)
        batch_action = getattr(args, "action", None)
        sessions_cnt = getattr(args, "sessions", 30)

        oy = Oyantra(oy_file)
        engine = DriftEngine(oy)
        report = engine.analyze(recent_sessions_count=sessions_cnt, include_tasks=True, include_anchors=False)

        print(f"\n{'='*75}")
        print(f"  ☸ Oyantra Cognitive Drift Resolver (Nidra-Vichara)")
        print(f"{'='*75}")

        if not report.contradictions:
            print("  ✅ No active contradictions to resolve. Memory state is fully unified.\n")
            sys.exit(0)

        print(f"  Found {len(report.contradictions)} contradiction(s) requiring resolution:\n")

        for idx, c in enumerate(report.contradictions, 1):
            print(f"  [{idx}/{len(report.contradictions)}] [{c.severity}] {c.source_type.capitalize()} '{c.source_identifier}' vs {c.target_type} '{c.target_identifier}'")
            print(f"      Conflict:       {c.explanation}")
            print(f"      Source Text:    \"{c.source_text}\"")
            print(f"      Target Text:    \"{c.target_text}\"")

            chosen_action = None
            if batch_action:
                chosen_action = "supersede_belief" if batch_action == "supersede" else (
                    "revert_decision" if batch_action == "revert" else batch_action
                )
            elif auto_mode:
                if c.severity == "HIGH" and c.contradiction_type == "ARCHITECTURAL_DRIFT":
                    chosen_action = "quarantine"
                elif c.contradiction_type in ("DIRECT_NEGATION", "BUDGET_VIOLATION"):
                    chosen_action = "supersede_belief"
                else:
                    chosen_action = "dismiss"
            else:
                print("\n      Choose resolution action:")
                print("        [1] Supersede Belief (accept new decision, supersede previous belief)")
                print("        [2] Revert Decision (record revert in session log)")
                print("        [3] Quarantine Decision (quarantine for manual review)")
                print("        [4] Dismiss (acknowledge and ignore warning)")
                print("        [q] Quit resolver")
                try:
                    choice = input("      Select option [1-4/q]: ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    print("\n\nResolver aborted.")
                    sys.exit(0)

                if choice == "1":
                    chosen_action = "supersede_belief"
                elif choice == "2":
                    chosen_action = "revert_decision"
                elif choice == "3":
                    chosen_action = "quarantine"
                elif choice == "4":
                    chosen_action = "dismiss"
                elif choice in ("q", "quit", "exit"):
                    print("Exiting resolver.")
                    sys.exit(0)
                else:
                    print("Invalid option. Skipping contradiction.")
                    continue

            if chosen_action:
                res = engine.resolve_contradiction(c, chosen_action)
                print(f"      -> Action executed: {chosen_action} ({res.get('status', 'done')})\n")

        print("  ✨ All selected resolutions applied. Run `yantra drift scan` to verify.\n")
        sys.exit(0)
    elif args.command in ["mesh", "mandala", "push", "pull", "soul"]:
        from oyantra.yantra_mesh import GitMeshEngine, SoulMatrix, VERSION as MESH_VERSION
        import json

        # Determine action
        if args.command in ("push", "pull", "soul"):
            action = args.command
        else:
            action = getattr(args, "mesh_action", None) or "sync"

        as_json = getattr(args, "json", False)

        if action == "soul":
            matrix = SoulMatrix()
            if getattr(args, "switch", None):
                res = matrix.set_active_role(args.switch)
                if as_json:
                    print(json.dumps(res, indent=2))
                else:
                    print(f"\n  ☸ Active Soul Persona switched to: @{res['active_role']}\n")
                sys.exit(0)
            elif getattr(args, "current", False):
                if as_json:
                    print(json.dumps({"active_role": matrix.get_active_role()}))
                else:
                    print(f"@{matrix.get_active_role()}")
                sys.exit(0)
            elif getattr(args, "context", False):
                if not oy:
                    print("[!] Working context requires an active Chitrapat.")
                    sys.exit(1)
                ctx = matrix.get_role_context(oy)
                if as_json:
                    print(json.dumps(ctx, indent=2, default=str))
                else:
                    print(f"\n{'='*75}")
                    print(f"  ☸ Soul Persona Working Context: @{ctx['role']} ({ctx['info']['title']})")
                    print(f"{'='*75}")
                    print(f"  Description: {ctx['info']['description']}\n")
                    print(f"  Active Tasks ({len(ctx['active_tasks'])}):")
                    for t in ctx['active_tasks']:
                        print(f"    • [{t.get('Priority', 'Medium')}] {t.get('Task', '')} ({t.get('Status', 'Pending')})")
                    print(f"\n  Open Loops ({len(ctx['open_loops'])}):")
                    for l in ctx['open_loops']:
                        print(f"    • {l.get('Topic', '')}: {l.get('Context', '')}")
                    print()
                sys.exit(0)
            else:
                roles = matrix.list_roles(oy)
                if as_json:
                    print(json.dumps(roles, indent=2))
                else:
                    print(f"\n{'='*75}")
                    print(f"  ☸ Oyantra Swarm Soul Matrix (Role Partitioning)")
                    print(f"{'='*75}")
                    active = matrix.get_active_role()
                    for r in roles:
                        marker = "▶" if r["is_active"] else " "
                        print(f"  {marker} {r['tag']:<12} | {r['title']:<24} | Tasks: {r['tasks_count']} | Loops: {r['open_loops_count']}")
                        print(f"    Description: {r['description']}")
                    print(f"\n  💡 Active role: @{active}")
                    print(f"  💡 Use `yantra mesh soul --switch <role>` to activate a persona.\n")
                sys.exit(0)

        # Mesh actions (push, pull, sync) require oy
        if not oy:
            print("[!] Mesh commands require an active Chitrapat. Run 'yantra bootstrap' first.")
            sys.exit(1)

        engine = GitMeshEngine(oy)

        if action == "push":
            commit_msg = getattr(args, "message", None)
            rep = engine.push(commit_message=commit_msg)
            if as_json:
                print(json.dumps(rep.to_dict(), indent=2))
            else:
                print(f"\n{'='*75}")
                print(f"  ☸ Oyantra Team Memory Mesh Push (Mandala v{MESH_VERSION})")
                print(f"{'='*75}")
                print(f"  Exported Records:  {rep.exported_records}")
                print(f"  Mesh Directory:    {rep.mesh_dir}")
                if rep.git_commit_sha:
                    print(f"  Git Commit SHA:    {rep.git_commit_sha}")
                print("  ✅ Team memory state exported to repository mesh.\n")
            sys.exit(0)

        elif action == "pull":
            rep = engine.pull()
            if as_json:
                print(json.dumps(rep.to_dict(), indent=2))
            else:
                print(f"\n{'='*75}")
                print(f"  ☸ Oyantra Team Memory Mesh Pull (Mandala v{MESH_VERSION})")
                print(f"{'='*75}")
                print(f"  Imported Records:     {rep.imported_records}")
                print(f"  Merged New:           {rep.merged_new}")
                print(f"  Identical (Skipped):  {rep.merged_identical}")
                print(f"  Conflicts Quarantined:{rep.conflicts_quarantined}")
                if rep.conflicts_quarantined > 0:
                    print("  ⚠️  Conflicting records routed to Corrections with 'Pending' status.")
                    print("  💡 Run `yantra corrections` to review and approve them.")
                print("  ✅ Remote memory mesh reconciled into local Chitrapat.\n")
            sys.exit(0)

        elif action == "sync":
            commit_msg = getattr(args, "message", None)
            rep = engine.sync(commit_message=commit_msg)
            if as_json:
                print(json.dumps(rep.to_dict(), indent=2))
            else:
                print(f"\n{'='*75}")
                print(f"  ☸ Oyantra Team Memory Mesh Sync (Mandala v{MESH_VERSION})")
                print(f"{'='*75}")
                print(f"  Imported Records:     {rep.imported_records}")
                print(f"  Merged New:           {rep.merged_new}")
                print(f"  Identical (Skipped):  {rep.merged_identical}")
                print(f"  Conflicts Quarantined:{rep.conflicts_quarantined}")
                print(f"  Exported Records:     {rep.exported_records}")
                if rep.git_commit_sha:
                    print(f"  Git Commit SHA:       {rep.git_commit_sha}")
                print("  ✅ Bi-directional team memory mesh synchronization complete.\n")
            sys.exit(0)
    elif args.command == "open":
        if sys.platform == "darwin":
            subprocess.run(["open", oy_file])
        elif sys.platform == "win32":
            os.startfile(oy_file)
        else:
            subprocess.run(["xdg-open", oy_file])
    elif args.command == "schedule":
        print("To schedule the daily digest, add this to your crontab (crontab -e):")
        print(f"0 18 * * * {sys.executable} {script_dir}/yantra_digest.py --file {oy_file}")
    elif args.command in ["stop", "kill"]:
        stop_background_servers()

if __name__ == "__main__":
    main()
