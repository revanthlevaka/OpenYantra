"""
yantra_drift.py -- Counterfactual Dreaming & Cognitive Drift Engine (Nidra-Vichara)
OpenYantra v6.6.0 ("Nidra-Vichara" / निद्रा-विचार)

Mimics biological slow-wave and REM sleep dreaming to evaluate new session decisions,
active tasks, and code changes against foundational beliefs and architectural invariants.
Builds a pairwise contradiction matrix, simulates counterfactual failure scenarios,
and surfaces cognitive drift warnings in morning briefings and interactive CLI resolvers.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("openyantra.drift")
VERSION = "7.0.0"

# Opposing polarity terms for direct negation detection
OPPOSING_POLARITY_PAIRS = [
    (r"\balways\b", r"\bnever\b"),
    (r"\benable\b|\benabled\b", r"\bdisable\b|\bdisabled\b"),
    (r"\bprefer\b|\buse\b", r"\bavoid\b|\bforbid\b|\bdo not use\b"),
    (r"\bonline\b|\bcloud\b", r"\boffline\b|\blocal-first\b|\blocal\b"),
    (r"\bpublic\b", r"\bprivate\b|\bzero-retention\b"),
    (r"\basync\b|\basynchronous\b", r"\bsync\b|\bsynchronous\b"),
    (r"\bmutable\b", r"\bimmutable\b"),
    (r"\bcentralized\b", r"\bdecentralized\b|\bpeer-to-peer\b"),
    (r"\bmonolith\b|\bmonolithic\b", r"\bmicroservice\b|\bmodular\b"),
    (r"\bclient-side\b", r"\bserver-side\b"),
    (r"\bauto\b|\bautomatic\b", r"\bmanual\b"),
]

# Standard architectural invariants for OpenYantra-enabled systems
DEFAULT_ARCHITECTURAL_INVARIANTS = [
    {
        "topic": "Local-First Privacy",
        "invariant": "OpenYantra systems operate local-first with zero unauthorized cloud retention.",
        "forbidden_terms": ["cloud-only storage", "transmit raw memory to third party", "mandatory cloud sync"],
        "severity": "HIGH",
    },
    {
        "topic": "Ground Truth Primacy",
        "invariant": "Chitrapat (.ods) is canonical ground truth; SQLite and caches are ephemeral derivatives.",
        "forbidden_terms": ["sqlite is canonical ground truth", "bypass ods ground truth", "drop ods support"],
        "severity": "HIGH",
    },
    {
        "topic": "Latency Budget SLA",
        "invariant": "Read and inject operations must adhere to sub-5ms latency budgets under high row counts.",
        "forbidden_terms": ["unbounded scan on write", "blocking network request in hot path", "full file scan on each token"],
        "severity": "MEDIUM",
    },
]


@dataclass
class Contradiction:
    """Represents a pairwise conflict between memory items, code anchors, or invariants."""
    id: str
    source_type: str        # "decision", "task", "session_log", "anchor"
    source_identifier: str
    source_text: str
    target_type: str        # "belief", "principle", "invariant"
    target_identifier: str
    target_text: str
    contradiction_type: str # "DIRECT_NEGATION", "BUDGET_VIOLATION", "ARCHITECTURAL_DRIFT", "SEMANTIC_OPPOSITION"
    severity: str           # "HIGH", "MEDIUM", "LOW"
    confidence: float       # 0.0 to 1.0
    explanation: str
    counterfactual_simulation: str
    proposed_resolutions: List[Dict[str, str]] = field(default_factory=list)
    status: str = "ACTIVE"  # "ACTIVE", "RESOLVED", "DISMISSED", "QUARANTINED"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DriftReport:
    """Comprehensive analysis report of cognitive drift and contradiction matrix."""
    contradictions: List[Contradiction] = field(default_factory=list)
    drift_score: float = 0.0  # 0.0 (aligned) to 1.0 (critical divergence)
    scanned_beliefs: int = 0
    scanned_decisions: int = 0
    scanned_tasks: int = 0
    scanned_anchors: int = 0
    actionable_recommendations: List[str] = field(default_factory=list)
    simulation_notes: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contradictions": [c.to_dict() for c in self.contradictions],
            "drift_score": round(self.drift_score, 3),
            "scanned_beliefs": self.scanned_beliefs,
            "scanned_decisions": self.scanned_decisions,
            "scanned_tasks": self.scanned_tasks,
            "scanned_anchors": self.scanned_anchors,
            "actionable_recommendations": self.actionable_recommendations,
            "simulation_notes": self.simulation_notes,
            "timestamp": self.timestamp,
        }


def _tokenize(text: str) -> Set[str]:
    """Tokenizes text into normalized alphanumeric keywords of length > 2."""
    words = re.findall(r"\b[a-zA-Z0-9_\-]{3,}\b", text.lower())
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was",
        "were", "has", "have", "had", "will", "would", "should", "could",
        "our", "all", "each", "into", "than", "then", "been", "when", "user",
    }
    return {w for w in words if w not in stop_words}


def _extract_numerical_budget(text: str) -> Optional[Tuple[str, float, str]]:
    """
    Extracts metrics budgets like '< 5ms', 'sub-5ms', 'under 100ms', '10000 rows'.
    Returns (metric_type, numeric_value, unit).
    """
    match = re.search(r"(?:sub-|under\s*|<|<=)?\s*(\d+(?:\.\d+)?)\s*(ms|seconds|sec|s|tokens|rows|mb|gb|kb)", text, re.I)
    if match:
        val = float(match.group(1))
        unit = match.group(2).lower()
        m_type = "latency" if unit in ("ms", "s", "sec", "seconds") else "capacity"
        return (m_type, val, unit)
    return None


class ContradictionMatrix:
    """
    Pairwise semantic negation and contradiction matrix.
    Identifies semantic clashes between recent changes and established ground truth.
    """

    def __init__(self, architectural_invariants: Optional[List[Dict[str, Any]]] = None):
        self.invariants = architectural_invariants or DEFAULT_ARCHITECTURAL_INVARIANTS

    def check_direct_negation(
        self, text_a: str, text_b: str
    ) -> Optional[Tuple[str, float, str]]:
        """
        Checks if text_a and text_b share common topics/entities but contain
        explicit opposing polarities (e.g. 'always use X' vs 'never use X').
        Returns (contradiction_type, confidence, explanation) if detected.
        """
        tokens_a = _tokenize(text_a)
        tokens_b = _tokenize(text_b)
        overlap = tokens_a.intersection(tokens_b)

        # Require topical overlap (shared entity or subject matter)
        if len(overlap) < 1:
            return None

        # Check opposing polarities
        for pat_pos, pat_neg in OPPOSING_POLARITY_PAIRS:
            pos_in_a = bool(re.search(pat_pos, text_a, re.I))
            neg_in_b = bool(re.search(pat_neg, text_b, re.I))
            neg_in_a = bool(re.search(pat_neg, text_a, re.I))
            pos_in_b = bool(re.search(pat_pos, text_b, re.I))

            if (pos_in_a and neg_in_b) or (neg_in_a and pos_in_b):
                shared_kw = ", ".join(sorted(list(overlap))[:3])
                confidence = 0.85 if len(overlap) >= 2 else 0.70
                explanation = (
                    f"Direct polarity opposition detected regarding '{shared_kw}': "
                    f"One statement mandates/prefers what the other forbids/avoids."
                )
                return ("DIRECT_NEGATION", confidence, explanation)

        # Check semantic replacement/reversal phrases (e.g. 'switched from X to Y' vs 'only use X')
        reversal_match = re.search(r"(?:switch(?:ed)?|migrat(?:ed)?|replac(?:ed)?|abandon(?:ed)?)\s+(?:from\s+)?([a-zA-Z0-9_\-]+)\s+(?:to|with)\s+([a-zA-Z0-9_\-]+)", text_a, re.I)
        if reversal_match:
            from_term = reversal_match.group(1).lower()
            if from_term in tokens_b and len(from_term) > 2:
                explanation = (
                    f"Statement reports switching away from '{from_term}', but "
                    f"target belief explicitly mandates '{from_term}'."
                )
                return ("SEMANTIC_OPPOSITION", 0.75, explanation)

        return None

    def check_budget_violation(
        self, text_a: str, text_b: str
    ) -> Optional[Tuple[str, float, str]]:
        """
        Checks if text_a violates an established numerical or latency budget in text_b.
        """
        budget_b = _extract_numerical_budget(text_b)
        if not budget_b:
            return None

        m_type_b, val_b, unit_b = budget_b

        # Check if text_a mentions exceeding or having a higher metric
        tokens_a = _tokenize(text_a)
        tokens_b = _tokenize(text_b)
        if not tokens_a.intersection(tokens_b) and not any(kw in text_a.lower() for kw in ("latency", "budget", "scan", "timeout", "slow")):
            return None

        budget_a = _extract_numerical_budget(text_a)
        if budget_a and budget_a[0] == m_type_b and budget_a[2] == unit_b:
            if budget_a[1] > val_b:
                explanation = (
                    f"Numerical budget violation: Statement reports {budget_a[1]}{unit_b}, "
                    f"which exceeds established constraint of {val_b}{unit_b}."
                )
                return ("BUDGET_VIOLATION", 0.90, explanation)

        # Check descriptive breach phrases (e.g., 'unbounded scan', 'blocking latency', '10x slower')
        if m_type_b == "latency" and re.search(r"\b(?:unbounded|full\s+scan|blocking|slow|high\s+latency)\b", text_a, re.I):
            explanation = (
                f"Operational latency breach: Statement introduces unbounded/blocking operations "
                f"conflicting with established {val_b}{unit_b} SLA."
            )
            return ("BUDGET_VIOLATION", 0.75, explanation)

        return None

    def check_architectural_invariants(
        self, text: str
    ) -> Optional[Tuple[str, float, str, Dict[str, Any]]]:
        """
        Checks if text violates standard foundational architectural invariants.
        """
        lower = text.lower()
        for inv in self.invariants:
            for term in inv.get("forbidden_terms", []):
                if term in lower:
                    explanation = (
                        f"Architectural drift detected against foundational invariant '{inv['topic']}': "
                        f"Explicit violation phrase '{term}' found."
                    )
                    return ("ARCHITECTURAL_DRIFT", 0.90, explanation, inv)
        return None


def _query_local_model(
    prompt: str, provider: str = "auto", timeout_sec: float = 3.0
) -> Optional[str]:
    """
    Attempts to query local Apple Foundation Model or Ollama for simulation.
    Standalone implementation avoiding circular imports with yantra_nidra.
    """
    import shutil
    import subprocess
    import sys

    # 1. Check Apple Foundation Model on macOS
    if provider in ("auto", "afm") and sys.platform == "darwin":
        fm_path = shutil.which("fm") or "/usr/bin/fm"
        try:
            res = subprocess.run(
                [fm_path, "respond", "--no-stream", prompt],
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception as e:
            # Safe fallback if Apple FM is not installed or unlicensed
            logger.debug(f"[Drift] Apple FM simulation query skipped: {e}")

    # 2. Check local Ollama
    if provider in ("auto", "ollama"):
        import json
        import urllib.error
        import urllib.request
        try:
            payload = json.dumps({
                "model": "llama3.2:latest",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 128},
            }).encode("utf-8")
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": "OpenYantra-Drift/6.6"},
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    out = data.get("response", "").strip()
                    if out:
                        return out
        except Exception as e:
            # Safe fallback if Ollama is not active
            logger.debug(f"[Drift] Ollama simulation query skipped: {e}")

    return None


class DriftEngine:
    """
    OpenYantra Cognitive Drift & Counterfactual Dreaming Engine (Nidra-Vichara).
    Evaluates memory consistency, simulates failure dynamics, and orchestrates resolution.
    """

    def __init__(self, oy: Any, provider: str = "auto"):
        self.oy = oy
        self.provider = provider
        self.matrix = ContradictionMatrix()

    def _generate_counterfactual_heuristic(
        self, source_text: str, target_text: str, c_type: str
    ) -> str:
        """
        Generates deterministic, grounded counterfactual failure simulation.
        """
        if c_type == "BUDGET_VIOLATION":
            return (
                f"Counterfactual simulation: If changes ({source_text[:60]}...) are deployed alongside "
                f"the established requirement ({target_text[:60]}...), cumulative latency will degrade "
                f"under production loads, triggering SLA breach alerts and downstream client timeouts."
            )
        elif c_type == "ARCHITECTURAL_DRIFT":
            return (
                f"Counterfactual simulation: Adopting '{source_text[:60]}' compromises foundational "
                f"local-first trust invariants. Agent tools relying on zero-retention privacy guarantees "
                f"may leak context or reject external data paths."
            )
        else:
            return (
                f"Counterfactual simulation: Maintaining simultaneous adherence to '{source_text[:60]}' "
                f"and '{target_text[:60]}' creates an unresolved cognitive split. Autonomous agents will "
                f"produce non-deterministic or vacillating behaviors depending on prompt context routing."
            )

    def simulate_counterfactual(
        self, source_text: str, target_text: str, c_type: str
    ) -> str:
        """
        Simulates the counterfactual outcome using local LLM if available, or heuristic fallback.
        """
        if self.provider in ("auto", "afm", "ollama"):
            prompt = (
                f"Evaluate this architectural contradiction in an AI software system:\n"
                f"Statement A (Recent Change): \"{source_text}\"\n"
                f"Statement B (Established Belief): \"{target_text}\"\n\n"
                f"In 2 sentences, simulate what failure or runtime clash occurs if both are true."
            )
            llm_res = _query_local_model(prompt, provider=self.provider, timeout_sec=3.0)
            if llm_res and len(llm_res.strip()) > 20:
                return f"Simulated outcome (Local Model): {llm_res.strip()}"

        return self._generate_counterfactual_heuristic(source_text, target_text, c_type)

    def analyze(
        self,
        recent_sessions_count: int = 30,
        include_tasks: bool = True,
        include_anchors: bool = True,
        anchor_root: Optional[Path] = None,
    ) -> DriftReport:
        """
        Executes full cognitive drift analysis and contradiction matrix check.
        """
        from openyantra.core import (
            SHEET_BELIEFS,
            SHEET_SESSION_LOG,
            SHEET_TASKS,
            is_superseded,
        )

        report = DriftReport()
        contradictions: List[Contradiction] = []
        c_counter = 1

        # 1. Load active beliefs & principles
        raw_beliefs = self.oy.get_sheet(SHEET_BELIEFS)
        active_beliefs = [
            b for b in raw_beliefs
            if not is_superseded(b) and (b.get("Position") or b.get("Topic"))
        ]
        report.scanned_beliefs = len(active_beliefs)

        # 2. Extract recent session decisions
        raw_sessions = self.oy.get_sheet(SHEET_SESSION_LOG)
        recent_sessions = raw_sessions[-recent_sessions_count:] if raw_sessions else []
        session_decisions: List[Dict[str, Any]] = []

        for s_idx, s in enumerate(recent_sessions):
            dec_text = str(s.get("Decisions Made") or s.get("Decisions") or s.get("Decisions / Outputs") or "").strip()
            if dec_text and dec_text.lower() not in ("nan", "none", "n/a"):
                for part in dec_text.split(";"):
                    part_clean = part.strip()
                    if len(part_clean) >= 6:
                        session_decisions.append({
                            "session_id": str(s.get("Session ID") or f"Session-#{s_idx + 1}"),
                            "text": part_clean,
                            "date": str(s.get("Date") or ""),
                        })
        report.scanned_decisions = len(session_decisions)

        # 3. Extract active tasks
        active_tasks: List[Dict[str, Any]] = []
        if include_tasks:
            raw_tasks = self.oy.get_sheet(SHEET_TASKS)
            for t in raw_tasks:
                stat = str(t.get("Status") or "").lower()
                if stat in ("in progress", "pending", "active", "todo"):
                    title = str(t.get("Task") or t.get("Topic") or "").strip()
                    if title and title.lower() != "nan":
                        active_tasks.append({
                            "id": str(t.get("Task ID") or title[:20]),
                            "text": title,
                        })
            report.scanned_tasks = len(active_tasks)

        # 4. Extract code anchors if enabled
        anchors: List[Any] = []
        if include_anchors:
            try:
                from openyantra.yantra_anchors import AnchorScanner
                scanner = AnchorScanner(root_dir=anchor_root or Path.cwd())
                rep = scanner.scan()
                anchors = rep.anchors
                report.scanned_anchors = len(anchors)
            except Exception as e:
                # Code scanner optional
                logger.debug(f"[Drift] Anchor scanner optional during drift scan: {e}")

        # ── Check A: Decisions vs Architectural Invariants ───────────────
        for dec in session_decisions:
            inv_clash = self.matrix.check_architectural_invariants(dec["text"])
            if inv_clash:
                c_type, conf, expl, inv = inv_clash
                cid = f"DRIFT-{c_counter:03d}"
                c_counter += 1
                sim = self.simulate_counterfactual(dec["text"], inv["invariant"], c_type)
                contradictions.append(Contradiction(
                    id=cid,
                    source_type="decision",
                    source_identifier=dec["session_id"],
                    source_text=dec["text"],
                    target_type="invariant",
                    target_identifier=inv["topic"],
                    target_text=inv["invariant"],
                    contradiction_type=c_type,
                    severity=inv.get("severity", "HIGH"),
                    confidence=conf,
                    explanation=expl,
                    counterfactual_simulation=sim,
                    proposed_resolutions=[
                        {"action": "revert_decision", "label": "Revert conflicting decision in session log"},
                        {"action": "quarantine", "label": "Quarantine decision for security review"},
                        {"action": "dismiss", "label": "Acknowledge and dismiss warning"},
                    ]
                ))

        # ── Check B: Decisions vs Active Beliefs ───────────────────────────
        for dec in session_decisions:
            for b in active_beliefs:
                b_text = str(b.get("Position") or b.get("Topic") or "")
                b_topic = str(b.get("Topic") or "Belief")

                # Check 1: Direct Polarity Negation
                direct = self.matrix.check_direct_negation(dec["text"], b_text)
                if direct:
                    c_type, conf, expl = direct
                    cid = f"DRIFT-{c_counter:03d}"
                    c_counter += 1
                    sim = self.simulate_counterfactual(dec["text"], b_text, c_type)
                    contradictions.append(Contradiction(
                        id=cid,
                        source_type="decision",
                        source_identifier=dec["session_id"],
                        source_text=dec["text"],
                        target_type="belief",
                        target_identifier=b_topic,
                        target_text=b_text,
                        contradiction_type=c_type,
                        severity="HIGH",
                        confidence=conf,
                        explanation=expl,
                        counterfactual_simulation=sim,
                        proposed_resolutions=[
                            {"action": "supersede_belief", "label": f"Supersede belief '{b_topic}' with new decision"},
                            {"action": "revert_decision", "label": "Revert decision in session log"},
                            {"action": "quarantine", "label": "Quarantine decision pending review"},
                            {"action": "dismiss", "label": "Dismiss (accept coexistence as an exception)"},
                        ]
                    ))
                    continue

                # Check 2: Budget Violations
                budget = self.matrix.check_budget_violation(dec["text"], b_text)
                if budget:
                    c_type, conf, expl = budget
                    cid = f"DRIFT-{c_counter:03d}"
                    c_counter += 1
                    sim = self.simulate_counterfactual(dec["text"], b_text, c_type)
                    contradictions.append(Contradiction(
                        id=cid,
                        source_type="decision",
                        source_identifier=dec["session_id"],
                        source_text=dec["text"],
                        target_type="belief",
                        target_identifier=b_topic,
                        target_text=b_text,
                        contradiction_type=c_type,
                        severity="MEDIUM",
                        confidence=conf,
                        explanation=expl,
                        counterfactual_simulation=sim,
                        proposed_resolutions=[
                            {"action": "revert_decision", "label": "Revert or adjust decision parameters to fit budget"},
                            {"action": "supersede_belief", "label": f"Increase budget in belief '{b_topic}'"},
                            {"action": "dismiss", "label": "Dismiss warning"},
                        ]
                    ))

        # ── Check C: Active Tasks vs Active Beliefs ───────────────────────
        for t in active_tasks:
            for b in active_beliefs:
                b_text = str(b.get("Position") or b.get("Topic") or "")
                b_topic = str(b.get("Topic") or "Belief")

                direct = self.matrix.check_direct_negation(t["text"], b_text)
                if direct:
                    c_type, conf, expl = direct
                    cid = f"DRIFT-{c_counter:03d}"
                    c_counter += 1
                    sim = self.simulate_counterfactual(t["text"], b_text, c_type)
                    contradictions.append(Contradiction(
                        id=cid,
                        source_type="task",
                        source_identifier=t["id"],
                        source_text=t["text"],
                        target_type="belief",
                        target_identifier=b_topic,
                        target_text=b_text,
                        contradiction_type=c_type,
                        severity="MEDIUM",
                        confidence=conf,
                        explanation=expl,
                        counterfactual_simulation=sim,
                        proposed_resolutions=[
                            {"action": "cancel_task", "label": f"Cancel or update task '{t['id']}'"},
                            {"action": "supersede_belief", "label": f"Supersede belief '{b_topic}' to permit task"},
                            {"action": "dismiss", "label": "Dismiss warning"},
                        ]
                    ))

        # ── Check D: Code Anchors pointing to Superseded Beliefs ──────────
        for anchor in anchors:
            if getattr(anchor, "status", "") == "superseded":
                cid = f"DRIFT-{c_counter:03d}"
                c_counter += 1
                explanation = (
                    f"Code anchor '@yantra:{anchor.kind}({anchor.identifier})' at {anchor.file_path.name}:{anchor.line_number} "
                    f"references a memory item that has been superseded or invalidated in Chitrapat.ods."
                )
                sim = (
                    f"Counterfactual simulation: The source code enclosing '{anchor.symbol_name or anchor.identifier}' "
                    f"relies on outdated architectural assumptions that the ground truth has already superseded."
                )
                contradictions.append(Contradiction(
                    id=cid,
                    source_type="anchor",
                    source_identifier=f"{anchor.file_path.name}:{anchor.line_number}",
                    source_text=anchor.raw_line.strip(),
                    target_type="belief",
                    target_identifier=anchor.identifier,
                    target_text="[Superseded Memory Row]",
                    contradiction_type="SUPERSEDED_VIOLATION",
                    severity="LOW",
                    confidence=0.95,
                    explanation=explanation,
                    counterfactual_simulation=sim,
                    proposed_resolutions=[
                        {"action": "update_anchor", "label": "Update code annotation to reference active memory"},
                        {"action": "dismiss", "label": "Dismiss warning"},
                    ]
                ))

        report.contradictions = contradictions

        # Calculate composite Drift Score
        if not contradictions:
            report.drift_score = 0.0
        else:
            # Weighted severity sum
            weight_map = {"HIGH": 0.40, "MEDIUM": 0.20, "LOW": 0.10}
            total_weight = sum(weight_map.get(c.severity, 0.15) * c.confidence for c in contradictions)
            # Normalize via sigmoid-like curve capped at 1.0
            report.drift_score = min(1.0, round(1.0 - math.exp(-total_weight), 3))

        # Actionable recommendations
        recs: List[str] = []
        if contradictions:
            high_count = sum(1 for c in contradictions if c.severity == "HIGH")
            if high_count > 0:
                recs.append(f"Resolve {high_count} high-severity architectural contradiction(s) immediately using `yantra resolve`.")
            med_count = sum(1 for c in contradictions if c.severity == "MEDIUM")
            if med_count > 0:
                recs.append(f"Audit {med_count} budget or task misalignment(s) before closing open loops.")
        else:
            recs.append("Cognitive alignment is optimal. No architectural contradictions detected.")
        report.actionable_recommendations = recs

        return report

    def resolve_contradiction(
        self,
        contradiction: Contradiction,
        chosen_action: str,
        resolution_notes: str = "",
    ) -> Dict[str, Any]:
        """
        Executes resolution action for a detected contradiction:
        - supersede_belief: Marks target belief as superseded by the new decision.
        - revert_decision: Appends a revert record to Session Log.
        - quarantine: Moves decision to Quarantine sheet for security review.
        - dismiss: Marks status as DISMISSED without mutating memory sheets.
        """
        from openyantra.core import (
            SHEET_BELIEFS,
            SHEET_CORRECTIONS,
            SHEET_SESSION_LOG,
            WriteRequest,
        )

        action = chosen_action.lower().strip()
        result = {"status": "success", "action": action, "contradiction_id": contradiction.id}

        if action == "supersede_belief":
            notes = resolution_notes or f"Superseded during Nidra-Vichara resolution by {contradiction.source_identifier}"
            req = WriteRequest(
                requesting_agent="VicharaResolver",
                sheet=SHEET_BELIEFS,
                operation="supersede",
                row_identifier=contradiction.target_identifier,
                fields={"Superseded_By": f"{notes} ({contradiction.source_text[:50]})"},
                confidence="High",
                source="User-stated",
            )
            write_res = self.oy.request_write(req)
            result["write_result"] = write_res
            contradiction.status = "RESOLVED"

        elif action == "revert_decision":
            notes = resolution_notes or f"Reverted decision from {contradiction.source_identifier} due to contradiction with {contradiction.target_identifier}"
            req = WriteRequest(
                requesting_agent="VicharaResolver",
                sheet=SHEET_SESSION_LOG,
                operation="add",
                fields={
                    "Session ID": f"Revert-{datetime.now(timezone.utc).strftime('%H%M%S')}",
                    "Date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "Topic": "Cognitive Drift Reconciliation",
                    "Decisions Made": f"Reverted decision: \"{contradiction.source_text}\"; {notes}",
                    "Status": "Completed",
                },
                confidence="High",
                source="User-stated",
            )
            write_res = self.oy.request_write(req)
            result["write_result"] = write_res
            contradiction.status = "RESOLVED"

        elif action in ("quarantine", "pending_review"):
            req = WriteRequest(
                requesting_agent="VicharaResolver",
                sheet=SHEET_CORRECTIONS,
                operation="add",
                fields={
                    "Target Sheet": "🧠 Beliefs",
                    "Row Identifier": contradiction.target_identifier,
                    "Field": "Position",
                    "Proposed Value": contradiction.source_text,
                    "Reason": f"Cognitive drift clash with {contradiction.target_identifier}: {contradiction.explanation}",
                    "Status": "Pending",
                    "Proposed By": "VicharaResolver",
                    "Proposed At": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "Notes": f"Quarantined due to contradiction: {contradiction.explanation}",
                },
                confidence="High",
                source="System",
            )
            write_res = self.oy.request_write(req)
            result["write_result"] = write_res
            contradiction.status = "QUARANTINED"
            result["write_result"] = write_res
            contradiction.status = "QUARANTINED"

        elif action in ("dismiss", "ignore"):
            contradiction.status = "DISMISSED"
            result["message"] = "Contradiction dismissed by user preference."

        else:
            result["status"] = "unsupported_action"
            result["message"] = f"Action '{action}' is not supported."

        return result
