"""Design single-source-of-truth guards: generated files in sync, no emoji, hues match tokens."""
import json, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKENS = json.loads((ROOT / "design/tokens.json").read_text())
ALLOWED = set(TOKENS["allowed_text_glyphs"]) | {"✓", "✗", "▶", "★"}
# Legacy storage keys inside Chitrapat files: never displayed, see openyantra/glyphs.py
KEYS = ["🗂 INDEX", "👤 Identity", "🎯 Goals", "🚀 Projects", "👥 People", "💡 Preferences", "🧠 Beliefs",
        "✅ Tasks", "🔓 Open Loops", "📅 Session Log", "⚙️ Agent Config", "⚙ Agent Config", "📒 Agrasandhanī",
        "📥 Inbox", "📊 Stats", "✏️ Corrections", "✏ Corrections", "🔒 Quarantine", "🛡️ Security Log", "🛡 Security Log"]
def _is_emoji(ch):
    """Pictographs/emoji U+1F000-1FAFF, keyboard U+2328, symbols and dingbats U+2600-27BF, stars U+2B50/2B55.
    Plain code-point comparisons: no regex character class, so no overlapping ranges."""
    cp = ord(ch)
    return 0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or cp in (0x2328, 0x2B50, 0x2B55)
SKIP = {".git", "design", "__pycache__", "node_modules"}
BIN = {".png", ".ods", ".db", ".pyc", ".gif", ".jpg", ".ico", ".shm", ".wal"}


def test_generated_files_in_sync():
    r = subprocess.run([sys.executable, str(ROOT / "design/build.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_no_emoji_outside_storage_keys():
    bad = {}
    for p in ROOT.rglob("*"):
        if not p.is_file() or set(p.relative_to(ROOT).parts) & SKIP or p.suffix in BIN or p.name.startswith("chitrapat"):
            continue
        if p.name == "test_design_ssot.py":
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for k in KEYS:
            t = t.replace(k, "")
        hits = [ch for ch in t if _is_emoji(ch) and ch not in ALLOWED]
        if hits:
            bad[str(p.relative_to(ROOT))] = hits[:5]
    assert not bad, bad


def test_page_hues_match_tokens():
    for page in ("website/index.html", "website/docs.html", "UI/v4/dashboard.html"):
        t = (ROOT / page).read_text(encoding="utf-8")
        for name, hexv in TOKENS["hue"].items():
            for m in re.finditer(r"--%s\s*:\s*(#[0-9a-fA-F]{3,8})" % name, t):
                assert m.group(1).lower() == hexv.lower(), f"{page}: --{name} {m.group(1)} != {hexv}"
