"""
yantra_anchors.py -- Code-Level Semantic Anchoring (@yantra AST Linking)
OpenYantra v6.5.0 ("Sutra-Baddha" / सूत्र-बद्ध)

Scans source code repositories for `@yantra` directives, extracts enclosing AST symbols,
and bi-directionally links code definitions to living memory items in Chitrapat.ods.
"""

from __future__ import annotations

import ast
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("openyantra.anchors")
VERSION = "7.0.0"

# Supported source file extensions
SUPPORTED_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".rs",
    ".go",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".java",
    ".kt",
    ".swift",
    ".rb",
    ".php",
    ".cs",
    ".sh",
    ".bash",
    ".zsh",
    ".sql",
}

# Directories always excluded during recursive scans
DEFAULT_IGNORED_DIRS = {
    ".git",
    ".svn",
    ".hg",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    "target",
    ".idea",
    ".vscode",
    "htmlcov",
    ".tox",
    "docs",
    "site",
}

# Regex to detect in-code @yantra directives
# Pattern A: @yantra:kind(identifier) or @yantra:kind("identifier")
# Pattern B: @yantra(kind="identifier")
ANCHOR_REGEX = re.compile(
    r"""
    @yantra
    (?:
        :(?P<kind_a>belief|loop|decision|task|goal|principle)
        \s*\(\s*["']?(?P<id_a>[^)"'\n]+)["']?\s*\)
    |
        \s*\(\s*(?P<kind_b>belief|loop|decision|task|goal|principle)
        \s*=\s*["'](?P<id_b>[^"'\n]+)["']\s*\)
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)


@dataclass
class CodeAnchor:
    """Represents a code-level semantic anchor referencing an OpenYantra memory item."""
    file_path: Path
    line_number: int
    kind: str  # belief, loop, decision, task, goal, principle
    identifier: str
    symbol_name: Optional[str] = None
    language: str = "generic"
    raw_line: str = ""
    status: str = "unknown"  # linked, orphan, superseded, resolved, completed
    matched_row: Optional[Dict[str, Any]] = None
    context_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": str(self.file_path),
            "line_number": self.line_number,
            "kind": self.kind,
            "identifier": self.identifier,
            "symbol_name": self.symbol_name,
            "language": self.language,
            "raw_line": self.raw_line.strip(),
            "status": self.status,
            "context_notes": self.context_notes,
        }


@dataclass
class AnchorReport:
    """Consolidated report of codebase anchors and link statuses."""
    anchors: List[CodeAnchor] = field(default_factory=list)
    scanned_files: int = 0
    scanned_lines: int = 0
    linked_count: int = 0
    orphan_count: int = 0
    superseded_count: int = 0
    resolved_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_anchors": len(self.anchors),
            "scanned_files": self.scanned_files,
            "scanned_lines": self.scanned_lines,
            "linked_count": self.linked_count,
            "orphan_count": self.orphan_count,
            "superseded_count": self.superseded_count,
            "resolved_count": self.resolved_count,
            "anchors": [a.to_dict() for a in self.anchors],
        }


def _detect_language(ext: str) -> str:
    """Maps file extension to common language label."""
    mapping = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".js": "javascript",
        ".jsx": "javascript",
        ".rs": "rust",
        ".go": "go",
        ".c": "c",
        ".cpp": "cpp",
        ".h": "c_header",
        ".hpp": "cpp_header",
        ".java": "java",
        ".kt": "kotlin",
        ".swift": "swift",
        ".rb": "ruby",
        ".php": "php",
        ".cs": "csharp",
        ".sh": "bash",
        ".bash": "bash",
        ".zsh": "zsh",
        ".sql": "sql",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".md": "markdown",
    }
    return mapping.get(ext.lower(), "generic")


class _PythonASTSymbolVisitor(ast.NodeVisitor):
    """
    Traverses Python AST to map line numbers to enclosing class/function symbol names.
    Handles nested functions, methods, async def, and classes.
    """

    def __init__(self):
        self.scope_stack: List[str] = []
        self.line_symbol_map: Dict[int, str] = {}
        self.symbol_spans: List[Tuple[int, int, str]] = []

    def _enter_scope(self, name: str, node: ast.AST):
        full_name = ".".join(self.scope_stack + [name])
        start_line = getattr(node, "lineno", 1)
        end_line = getattr(node, "end_lineno", start_line)
        self.symbol_spans.append((start_line, end_line, full_name))
        self.scope_stack.append(name)

    def _exit_scope(self):
        if self.scope_stack:
            self.scope_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._enter_scope(node.name, node)
        self.generic_visit(node)
        self._exit_scope()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._enter_scope(node.name, node)
        self.generic_visit(node)
        self._exit_scope()

    def visit_ClassDef(self, node: ast.ClassDef):
        self._enter_scope(node.name, node)
        self.generic_visit(node)
        self._exit_scope()

    def build_lookup(self):
        """Builds quick line-to-symbol resolver, preferring most specific scope."""
        # Sort spans by duration ascending so innermost nested functions win
        sorted_spans = sorted(
            self.symbol_spans,
            key=lambda item: (item[1] - item[0]),
        )
        for start, end, symbol in sorted_spans:
            # Also cover lines immediately preceding the function (decorators & docstrings)
            for ln in range(max(1, start - 3), end + 1):
                if ln not in self.line_symbol_map:
                    self.line_symbol_map[ln] = symbol


def _extract_symbol_from_regex(lines: List[str], line_idx: int) -> Optional[str]:
    """
    Fallback heuristic for non-Python or non-AST files:
    Looks ahead 1-3 lines to detect function or class declarations.
    """
    patterns = [
        re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z0-9_$]+)"),
        re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*="),
        re.compile(r"^\s*(?:pub\s+)?fn\s+([a-zA-Z0-9_]+)"),
        re.compile(r"^\s*(?:func\s+(?:\([^)]+\)\s*)?)([a-zA-Z0-9_]+)"),
        re.compile(r"^\s*(?:public|private|protected|static|\s)+[a-zA-Z0-9_<>[\]]+\s+([a-zA-Z0-9_]+)\s*\("),
        re.compile(r"^\s*(?:class|struct|interface|type)\s+([a-zA-Z0-9_$]+)"),
        re.compile(r"^\s*def\s+([a-zA-Z0-9_]+)"),
    ]

    total_lines = len(lines)
    for lookahead in range(1, 4):
        target_idx = line_idx + lookahead
        if target_idx < total_lines:
            target_line = lines[target_idx].strip()
            for pat in patterns:
                m = pat.match(target_line)
                if m:
                    return m.group(1)
    return None


class AnchorScanner:
    """Scans code files and directory trees for @yantra directives."""

    def __init__(self, root_dir: Path, ignored_dirs: Optional[Set[str]] = None):
        self.root_dir = Path(root_dir).resolve()
        self.ignored_dirs = ignored_dirs or DEFAULT_IGNORED_DIRS

    def scan_file(self, file_path: Path) -> List[CodeAnchor]:
        """Scans a single source file for @yantra directives."""
        anchors: List[CodeAnchor] = []
        path = Path(file_path).resolve()
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return anchors

        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            logger.debug(f"[Anchors] Cannot read {path}: {e}")
            return anchors

        lines = content.splitlines()
        lang = _detect_language(path.suffix)

        # Build AST line lookup if Python
        ast_symbol_lookup: Dict[int, str] = {}
        if lang == "python":
            try:
                tree = ast.parse(content, filename=str(path))
                visitor = _PythonASTSymbolVisitor()
                visitor.visit(tree)
                visitor.build_lookup()
                ast_symbol_lookup = visitor.line_symbol_map
            except Exception as e:
                logger.debug(f"[Anchors] AST parsing fallback for {path.name}: {e}")

        # Scan each line for directive
        for i, line in enumerate(lines, start=1):
            if "@yantra" not in line.lower():
                continue

            for match in ANCHOR_REGEX.finditer(line):
                kind = (match.group("kind_a") or match.group("kind_b") or "").lower()
                identifier = (match.group("id_a") or match.group("id_b") or "").strip()

                # Normalize kind aliases
                if kind == "principle":
                    kind = "belief"

                # Resolve enclosing symbol
                symbol = ast_symbol_lookup.get(i)
                if not symbol:
                    symbol = _extract_symbol_from_regex(lines, i - 1)

                anchor = CodeAnchor(
                    file_path=path,
                    line_number=i,
                    kind=kind,
                    identifier=identifier,
                    symbol_name=symbol,
                    language=lang,
                    raw_line=line,
                )
                anchors.append(anchor)

        return anchors

    def scan(self) -> AnchorReport:
        """Recursively scans directory tree for all @yantra anchors."""
        report = AnchorReport()
        if not self.root_dir.exists():
            return report

        all_anchors: List[CodeAnchor] = []
        files_scanned = 0
        lines_scanned = 0

        for root, dirs, files in os.walk(self.root_dir):
            # Prune ignored directories in-place
            dirs[:] = [d for d in dirs if d not in self.ignored_dirs and not d.startswith(".")]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext in SUPPORTED_EXTENSIONS:
                    fpath = Path(root) / file
                    file_anchors = self.scan_file(fpath)
                    all_anchors.extend(file_anchors)
                    files_scanned += 1
                    try:
                        with open(fpath, "rb") as f:
                            lines_scanned += sum(1 for _ in f)
                    except Exception as e:
                        # Non-critical line count failure on binary or unreadable file
                        logger.debug(f"[Anchors] Could not count lines in {fpath}: {e}")

        report.anchors = all_anchors
        report.scanned_files = files_scanned
        report.scanned_lines = lines_scanned
        return report


class AnchorLinker:
    """Cross-references scanned CodeAnchors with OpenYantra memory ground truth."""

    def __init__(self, openyantra_instance: Any):
        self.oy = openyantra_instance
        self._load_memory_indices()

    def _load_memory_indices(self):
        """Loads and pre-indexes memory sheets for fast topic and key lookup."""
        self.beliefs_by_topic: Dict[str, Dict[str, Any]] = {}
        self.loops_by_topic: Dict[str, Dict[str, Any]] = {}
        self.tasks_by_name: Dict[str, Dict[str, Any]] = {}
        self.session_decisions: List[Dict[str, Any]] = []

        try:
            # 1. Beliefs
            beliefs = self.oy.get_sheet("beliefs")
            for r in beliefs:
                t = str(r.get("Topic", "")).strip().lower()
                if t:
                    self.beliefs_by_topic[t] = r

            # 2. Open Loops
            loops = self.oy.get_sheet("open_loops")
            for r in loops:
                t = str(r.get("Topic", "")).strip().lower()
                if t:
                    self.loops_by_topic[t] = r

            # 3. Tasks
            tasks = self.oy.get_sheet("tasks")
            for r in tasks:
                t = str(r.get("Task", "")).strip().lower()
                if t:
                    self.tasks_by_name[t] = r

            # 4. Session Log Decisions
            sessions = self.oy.get_sheet("session_log")
            for r in sessions:
                decs = str(r.get("Decisions Made", "")).strip()
                if decs:
                    self.session_decisions.append(r)
        except Exception as e:
            logger.debug(f"[Anchors] Error loading memory indices: {e}")

    def _normalize(self, text: str) -> str:
        """Converts text into lowercase alphanumeric slug for fuzzy topic matching."""
        return re.sub(r"[^a-z0-9]", "", text.lower())

    def link_anchor(self, anchor: CodeAnchor) -> CodeAnchor:
        """Determines memory linkage status for a single CodeAnchor."""
        norm_id = self._normalize(anchor.identifier)
        kind = anchor.kind.lower()

        # ── 1. Belief Anchors ─────────────────────────────────────────────────
        if kind == "belief":
            matched: Optional[Dict[str, Any]] = None
            for topic, row in self.beliefs_by_topic.items():
                if norm_id in self._normalize(topic) or self._normalize(topic) in norm_id:
                    matched = row
                    break

            if matched:
                anchor.matched_row = matched
                superseded = str(matched.get("Superseded_By", "")).strip()
                if superseded and superseded.lower() not in ("", "none", "nan"):
                    anchor.status = "superseded"
                    anchor.context_notes = f"Warning: Belief was superseded by {superseded!r}"
                else:
                    anchor.status = "linked"
                    anchor.context_notes = f"Active belief (Confidence: {matched.get('Confidence', 'High')})"
            else:
                anchor.status = "orphan"
                anchor.context_notes = f"No active belief found matching {anchor.identifier!r}"

        # ── 2. Open Loop Anchors ──────────────────────────────────────────────
        elif kind == "loop":
            matched = None
            for topic, row in self.loops_by_topic.items():
                if norm_id in self._normalize(topic) or self._normalize(topic) in norm_id:
                    matched = row
                    break

            if matched:
                anchor.matched_row = matched
                resolved = str(matched.get("Resolved?", "")).strip().lower()
                if resolved in ("yes", "true", "resolved", "1"):
                    anchor.status = "resolved"
                    anchor.context_notes = f"Open loop was resolved ({matched.get('Resolution', 'Closed')})"
                else:
                    anchor.status = "linked"
                    anchor.context_notes = f"Active open loop (Priority: {matched.get('Priority', 'Medium')})"
            else:
                anchor.status = "orphan"
                anchor.context_notes = f"No open loop found matching {anchor.identifier!r}"

        # ── 3. Decision Anchors ───────────────────────────────────────────────
        elif kind == "decision":
            matched = None
            for row in self.session_decisions:
                decs = str(row.get("Decisions Made", "")).lower()
                if norm_id in self._normalize(decs):
                    matched = row
                    break

            if matched:
                anchor.matched_row = matched
                anchor.status = "linked"
                anchor.context_notes = f"Session decision from {matched.get('Date', 'History')}"
            else:
                anchor.status = "orphan"
                anchor.context_notes = f"No recorded session decision matching {anchor.identifier!r}"

        # ── 4. Task Anchors ───────────────────────────────────────────────────
        elif kind == "task":
            matched = None
            for task_name, row in self.tasks_by_name.items():
                if norm_id in self._normalize(task_name) or self._normalize(task_name) in norm_id:
                    matched = row
                    break

            if matched:
                anchor.matched_row = matched
                status = str(matched.get("Status", "")).strip().lower()
                if status in ("done", "completed", "cancelled"):
                    anchor.status = "completed"
                    anchor.context_notes = f"Task marked {matched.get('Status')}"
                else:
                    anchor.status = "linked"
                    anchor.context_notes = f"Active task (Priority: {matched.get('Priority', 'Medium')})"
            else:
                anchor.status = "orphan"
                anchor.context_notes = f"No task found matching {anchor.identifier!r}"

        else:
            anchor.status = "orphan"
            anchor.context_notes = f"Unknown anchor kind {kind!r}"

        return anchor

    def link_report(self, report: AnchorReport) -> AnchorReport:
        """Enriches all anchors in an AnchorReport with memory link statuses."""
        linked_cnt = 0
        orphan_cnt = 0
        superseded_cnt = 0
        resolved_cnt = 0

        for a in report.anchors:
            self.link_anchor(a)
            if a.status == "linked":
                linked_cnt += 1
            elif a.status == "orphan":
                orphan_cnt += 1
            elif a.status == "superseded":
                superseded_cnt += 1
            elif a.status in ("resolved", "completed"):
                resolved_cnt += 1

        report.linked_count = linked_cnt
        report.orphan_count = orphan_cnt
        report.superseded_count = superseded_cnt
        report.resolved_count = resolved_cnt
        return report

    def trace_symbol(self, query: str, report: Optional[AnchorReport] = None) -> List[CodeAnchor]:
        """Finds all code anchors that match a symbol, file, or topic name."""
        if report is None:
            scanner = AnchorScanner(Path.cwd())
            report = self.link_report(scanner.scan())

        norm_q = self._normalize(query)
        matches: List[CodeAnchor] = []
        for a in report.anchors:
            target_slug = self._normalize(f"{a.file_path} {a.symbol_name or ''} {a.identifier} {a.kind}")
            if norm_q in target_slug:
                matches.append(a)
        return matches

    def check_health(self, report: AnchorReport) -> Tuple[bool, List[str]]:
        """
        Evaluates health of codebase anchors.
        Returns (is_healthy, list_of_warning_strings).
        """
        warnings: List[str] = []

        for a in report.anchors:
            rel_path = a.file_path
            loc = f"{rel_path}:{a.line_number}"
            sym = f" ({a.symbol_name})" if a.symbol_name else ""

            if a.status == "superseded":
                warnings.append(
                    f"[SUPERSEDED] {loc}{sym}: Code depends on superseded belief '{a.identifier}'. {a.context_notes}"
                )
            elif a.status == "orphan":
                warnings.append(
                    f"[ORPHAN] {loc}{sym}: Directive '@yantra:{a.kind}({a.identifier})' does not exist in memory."
                )
            elif a.status in ("resolved", "completed"):
                warnings.append(
                    f"[STALE] {loc}{sym}: In-code directive '@yantra:{a.kind}({a.identifier})' references an already {a.status} item."
                )

        is_healthy = len(warnings) == 0
        return is_healthy, warnings
