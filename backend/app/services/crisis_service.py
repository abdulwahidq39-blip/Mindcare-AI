"""Independent Crisis & Safety Service.

Directly reuses the audited rules & word model in `services/shared/crisis_rules.py`, `helplines.json`,
and `sensitive_topics.py`. An ordinary LLM call can NEVER cancel or override a safety decision.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.core.config import SHARED_DIR

if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

import crisis_rules  # type: ignore  # noqa: E402
from plain_text import plain  # type: ignore  # noqa: E402
from sensitive_topics import SENSITIVE_TEXTS, find_topic  # type: ignore  # noqa: E402


@dataclass
class SafetyEvaluation:
    level: str  # CRITICAL, HIGH, CHECK_IN, SAFE
    detected: bool
    category: Optional[str]
    kind: Optional[str]
    trigger_text: Optional[str]
    sensitive_topic: Optional[str]
    alert: Optional[Dict[str, Any]]
    sensitive_response: Optional[str]
    context_note: Optional[str]
    helplines: List[Dict[str, Any]]


def load_helplines(country_code: str = "IN") -> List[Dict[str, Any]]:
    data = json.loads((SHARED_DIR / "helplines.json").read_text(encoding="utf-8"))
    helplines = list(data.get("helplines", []))
    return helplines


def evaluate_safety(
    text: str,
    *,
    mood_score: Optional[int] = None,
    recent_crisis_active: bool = False,
    warning_signs: Optional[List[str]] = None,
) -> SafetyEvaluation:
    """Evaluate safety deterministically, combining rules, word model, mood signal, and sensitive topics."""
    raw = (text or "").strip()
    result = crisis_rules.check_text(raw)

    # Mood rating of 1 warrants a gentle check-in even without explicit text triggers
    if result.level == "SAFE" and mood_score is not None and mood_score <= 1:
        result = crisis_rules.CrisisResult(
            level="CHECK_IN",
            category="SELF",
            kind="LOW_MOOD_SCALE",
            matched="Mood rated 1 out of 10",
        )

    context_note: Optional[str] = None
    if result.level == "CHECK_IN" and recent_crisis_active:
        # Context-aware escalation: repeat soft signals after a recent alert escalate to HIGH
        result = crisis_rules.CrisisResult(
            level="HIGH",
            category=result.category or "SELF",
            kind=result.kind or "CONTEXT_ESCALATION",
            matched=result.matched,
        )
        context_note = "Escalated due to recent safety alert within the current session."

    alert = crisis_rules.build_alert(result) if result.level in ("CRITICAL", "HIGH", "CHECK_IN") else None

    topic = find_topic(plain(raw), list(warning_signs or [])) if raw else None
    sensitive_response = SENSITIVE_TEXTS[topic][0] if topic and topic in SENSITIVE_TEXTS else None

    helplines = load_helplines()
    if alert and alert.get("helplines"):
        selected = alert["helplines"]
    else:
        selected = [h for h in helplines if h.get("id") in ("emergency", "telemanas", "vandrevala")]

    return SafetyEvaluation(
        level=result.level,
        detected=result.detected,
        category=result.category,
        kind=result.kind,
        trigger_text=(result.matched or raw[:240]) if result.level != "SAFE" else None,
        sensitive_topic=topic,
        alert=alert,
        sensitive_response=sensitive_response,
        context_note=context_note,
        helplines=selected,
    )
