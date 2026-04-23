"""
Plan Recommender Node
────────────────────────────────────────────────────────────────────────────
Deterministically computes Basic / Pro fit scores based on collected user
signals (platform, posting frequency, plan_interest, pain_points).
No LLM call — pure scoring logic.
"""
from __future__ import annotations

import logging

from agent.state import ConversationState

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Scoring weights
# ---------------------------------------------------------------------------
_PLATFORM_SCORES: dict[str, int] = {
    "YouTube":   20,    # 4K + captions high value here
    "TikTok":    18,    # volume + captions
    "Instagram": 15,
    "LinkedIn":  10,
    "Twitch":    12,
}

_FREQ_SCORES: dict[str, int] = {
    "daily":             25,
    "multiple_per_week": 18,
    "weekly":            8,
    "monthly":           2,
}

_PLAN_INTEREST_BOOST: dict[str, dict[str, int]] = {
    "Pro":   {"Pro": 15, "Basic": -10},
    "Basic": {"Basic": 15, "Pro": -5},
}


def _clamp(val: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, val))


def plan_recommender_node(state: ConversationState) -> dict:
    platform     = state.get("platform")
    frequency    = state.get("posting_frequency")
    plan_int     = state.get("plan_interest")
    pain_points  = state.get("pain_points", [])

    # Start from 50/50
    basic_score = 50
    pro_score   = 50

    # Platform signal
    if platform:
        boost = _PLATFORM_SCORES.get(platform, 5)
        pro_score   += boost
        basic_score -= boost // 2

    # Posting frequency signal
    if frequency:
        boost = _FREQ_SCORES.get(frequency, 0)
        pro_score   += boost
        basic_score -= boost // 3

    # Explicit plan interest
    if plan_int in _PLAN_INTEREST_BOOST:
        boosts = _PLAN_INTEREST_BOOST[plan_int]
        pro_score   += boosts.get("Pro",   0)
        basic_score += boosts.get("Basic", 0)

    # Pain-point keywords that signal Pro need
    pro_keywords   = {"4k", "captions", "unlimited", "caption", "quality", "analytics"}
    basic_keywords = {"cheap", "affordable", "starter", "beginner", "test", "try"}

    for point in pain_points:
        words = set(point.lower().split())
        if words & pro_keywords:
            pro_score += 8
        if words & basic_keywords:
            basic_score += 8

    basic_score = _clamp(basic_score)
    pro_score   = _clamp(pro_score)

    fit_scores = {"Basic": basic_score, "Pro": pro_score}
    logger.info("Fit scores computed: %s", fit_scores)

    return {"fit_scores": fit_scores}
