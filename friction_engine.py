"""
Friction Engine
----------------
Computes a "Cognitive Load Score" (0-100) from raw browser telemetry
(mouse velocity, hesitation, clicks, etc). Uses the exact same weighted
formula used to generate auragen_cognitive_load_dataset.csv, so you can
validate this engine's output against that dataset, or later swap this
hand-tuned formula for a trained ML model (e.g. scikit-learn).
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict


@dataclass
class Telemetry:
    mouse_velocity: float = 0.0        # px/s
    mouse_acceleration: float = 0.0    # px/s^2
    hesitation_time_ms: float = 0.0
    click_count: int = 0
    click_error_rate: float = 0.0      # 0-1
    scroll_jitter_count: int = 0
    correction_count: int = 0


def compute_cognitive_load_score(t: Telemetry) -> float:
    raw_score = (
        0.20 * (t.mouse_velocity / 650) * 100
        + 0.15 * (t.mouse_acceleration / 480) * 100
        + 0.20 * (t.hesitation_time_ms / 2800) * 100
        + 0.15 * (t.click_error_rate) * 100
        + 0.10 * (min(t.click_count, 10) / 10) * 100
        + 0.10 * (min(t.correction_count, 10) / 10) * 100
        + 0.10 * (min(t.scroll_jitter_count, 10) / 10) * 100
    )
    return round(max(0.0, min(100.0, raw_score)), 2)


def decide_ui_action(score: float, threshold: float = 75.0) -> str:
    if score >= threshold:
        return "trigger_wizard_regeneration"
    if score >= 50:
        return "simplify_field"
    if score >= 30:
        return "show_inline_hint"
    return "no_action"


@dataclass
class SessionFrictionTracker:
    """Keeps a rolling window of recent scores per session, so a single
    noisy event doesn't immediately trigger UI regeneration."""

    window_size: int = 5
    _sessions: Dict[str, Deque[float]] = field(default_factory=dict)

    def record_event(self, session_id: str, telemetry: Telemetry) -> Dict[str, float]:
        score = compute_cognitive_load_score(telemetry)
        history = self._sessions.setdefault(session_id, deque(maxlen=self.window_size))
        history.append(score)
        smoothed = round(sum(history) / len(history), 2)
        return {"instant_score": score, "smoothed_score": smoothed}

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
