# ☸ OpenYantra Ambient OS Menu Bar & Workspace Detection (`yantra menubar`)

**Target Audience:** Developers working across multiple repositories, terminal sessions, and editors simultaneously.  
**Version:** v6.4.0 ("Samsthana" / संस्थाना)  
**Supported Platforms:** macOS (Cocoa menu bar), Linux (X11 system tray), Windows (taskbar system tray), and Headless/CI (daemon).  

---

## 1. Overview & Architecture

Modern developers switch contexts constantly—between code editors (VS Code, Cursor, Windsurf, JetBrains), terminal tabs, and browser dashboards. Traditional memory systems require manual project switching or assume a single static working directory.

**OpenYantra Ambient OS Menu Bar ("Samsthana")** eliminates cognitive context switching by continuously sensing the developer's frontmost active workspace, auto-detecting the active project and repository, and dynamically anchoring memory to that specific context:

```mermaid
flowchart TD
    OS["OS Window / Process Manager\n(macOS osascript / Linux xdotool / Win PowerShell)"]
    -->|"1. Senses frontmost window & active app"| Detector["WorkspaceDetector\n(openyantra/workspace_detector.py)"]
    
    Detector -->|"2. Extract Project Name & Git Root"| Context["WorkspaceContext\n(Project: 'openyantra', Branch, Repo)"]
    
    Context -->|"3. Resolve Ground Truth"| ODS["Local .chitrapat.ods or Global Chitrapat"]
    
    ODS -->|"4. Calculate Cognitive State"| Stats["Counts: Active Loops, Tasks, Beliefs"]
    
    Stats -->|"5. Update Dynamic Tray Icon"| Tray["☸ System Tray / Menu Bar\n(Pystray + PIL Icon + Badge)"]
    
    Tray -->|"Quick Actions"| Actions["- Quick Capture Note\n- Open Desktop HUD (Cmd+Shift+Y)\n- Open Web Dashboard (:7331)\n- Trigger Sleep Consolidation (Nidra)\n- Reveal Chitrapat in Finder/Explorer"]
```

### Core Capabilities:
* **Zero-Friction Context Sensing:** Non-intrusive, lightweight process polling (default every 3 seconds) inspects window titles and frontmost process names across macOS, Linux, and Windows.
* **Local vs Global Memory Disambiguation:** If an individual repository has its own `.chitrapat.ods` or `chitrapat.ods`, the menubar automatically attaches to that local ground truth. Otherwise, it scopes global memory to the detected project.
* **At-a-Glance Cognitive Status:** The menu bar icon dynamically displays a visual badge indicator when unresolved open loops require attention.
* **One-Click Cognitive Control:** Instantly capture fleeting thoughts into your Inbox, invoke the Desktop HUD, trigger Nidra background sleep consolidation, or reveal the underlying `.chitrapat.ods` spreadsheet in your native file manager.
* **Headless Daemon Graceful Fallback:** If running on a headless server, remote SSH session, or inside Docker/CI without a GUI display, the menubar seamlessly falls back to daemon background monitoring without crashing.

---

## 2. Quickstart & CLI Commands

### Start the Ambient Menu Bar
```bash
yantra menubar
# Aliases:
yantra ambient
yantra tray
```

### Test Single Workspace Detection Cycle
To test how OpenYantra detects your current active window without launching the persistent tray loop:
```bash
yantra menubar --once
```

**Example Output:**
```text
=======================================================
  ☸ OpenYantra Ambient Workspace Detection
=======================================================
  Active Project:   openyantra
  Frontmost App:    Cursor
  Window Title:     openyantra_evolution_master_plan.md — openyantra — Cursor
  Workspace Root:   /Users/dev/openyantra
  Workbook (.ods):  /Users/dev/openyantra/chitrapat.ods (Local ground truth)
  Open Loops:       2
  Active Tasks:     5
  Beliefs Count:    18
  Detection Source: app_title:Cursor
```

### CLI Arguments & Options
| Flag | Short | Default | Description |
|---|---|---|---|
| `--interval` | `-i` | `3.0` | Polling frequency in seconds. |
| `--provider` | | `auto` | AI provider for Nidra sleep consolidation (`auto`, `afm`, `ollama`, `heuristic`). |
| `--once` | `--test` | `False` | Run one detection cycle and print detected workspace metadata to stdout. |
| `--daemon` | | `False` | Run in headless background daemon mode without displaying the GUI system tray. |

---

## 3. Platform Detection Details

### macOS (Cocoa Menu Bar)
Uses native `osascript` to query Apple System Events for the frontmost application process and window title:
```applescript
tell application "System Events"
    set frontProc to first application process whose frontmost is true
    set procName to name of frontProc
    set winTitle to name of front window of frontProc
    return procName & "|||" & winTitle
end tell
```
Quick Capture on macOS displays a native Cocoa input dialog with ⌘-key accessibility.

### Linux (X11 System Tray)
Uses `xdotool` to inspect `getactivewindow` and reads process identifiers from `/proc/{pid}/comm`.

### Windows (System Tray)
Uses a non-blocking PowerShell process query targeting `MainWindowHandle` and `MainWindowTitle`.

### Headless / Remote Environments
When running on remote servers or inside CI containers without a display server (`DISPLAY` unset or missing GUI libraries), `yantra menubar` automatically logs workspace transitions to `openyantra.ambient` and operates as a headless watcher daemon.

---

## 4. Privacy & Offline Security Guarantees

Like all OpenYantra subsystems, the Ambient Menu Bar conforms strictly to the **7/7 Consensus Architecture Rules**:
1. **Zero External Network Calls:** Workspace detection queries local operating system APIs only. No telemetry or window titles are ever sent over the network.
2. **Read-Only Inspection:** Window inspection is strictly non-intrusive and read-only.
3. **Local Ground Truth:** All state is persisted directly into your local `.chitrapat.ods` spreadsheet.
