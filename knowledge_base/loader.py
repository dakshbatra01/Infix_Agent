"""
KB Loader — loads autostream_kb.json and exposes a retrieve(query) function
that returns the most relevant sections as formatted text.

No vector DB needed at this scale. The retriever uses keyword scoring over
structured KB sections and returns the top-k matches.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Load the KB once at import time
# ---------------------------------------------------------------------------
_KB_PATH = Path(__file__).parent / "autostream_kb.json"

with open(_KB_PATH, "r") as f:
    KB: Dict = json.load(f)

# ---------------------------------------------------------------------------
# Build a flat list of (label, text) chunks for scoring
# ---------------------------------------------------------------------------

def _build_chunks() -> List[Tuple[str, str]]:
    chunks: List[Tuple[str, str]] = []

    # Plans
    for plan_name, plan_data in KB["plans"].items():
        text = (
            f"{plan_name} Plan — {plan_data['price']}. "
            f"Videos: {plan_data['videos_per_month']}. "
            f"Resolution: {plan_data['resolution']}. "
            f"Exports: {plan_data['exports']}. "
            f"AI Captions: {'Yes' if plan_data['ai_captions'] else 'No'}. "
            f"Support: {plan_data['support']}. "
            f"Best for: {plan_data['best_for']}."
        )
        chunks.append((f"plan_{plan_name.lower()}", text))

    # Features
    for feat_name, feat_data in KB["features"].items():
        text = (
            f"{feat_name.replace('_', ' ').title()} — "
            f"Available on: {', '.join(feat_data['available_on'])}. "
            f"{feat_data['description']} {feat_data['value_prop']}"
        )
        chunks.append((f"feature_{feat_name}", text))

    # Policies
    for policy_name, policy_data in KB["policies"].items():
        if isinstance(policy_data, dict):
            text = " ".join(str(v) for v in policy_data.values())
        else:
            text = str(policy_data)
        chunks.append((f"policy_{policy_name}", text))

    # FAQ
    for item in KB["faq"]:
        chunks.append(("faq", f"Q: {item['q']} A: {item['a']}"))

    # Company
    company = KB["company"]
    chunks.append((
        "company",
        f"AutoStream — {company['tagline']}. {company['users']} trust us. "
        f"Mission: {company['mission']} Contact: {company['contact']}"
    ))

    return chunks


_CHUNKS = _build_chunks()

# ---------------------------------------------------------------------------
# Retriever
# ---------------------------------------------------------------------------

def _score(query: str, text: str) -> int:
    """Simple keyword overlap score (case-insensitive)."""
    query_words = set(re.findall(r"\w+", query.lower()))
    text_words  = set(re.findall(r"\w+", text.lower()))
    return len(query_words & text_words)


def retrieve(query: str, top_k: int = 3) -> str:
    """
    Return the top-k most relevant KB chunks as a formatted string,
    ready to be injected into the LLM prompt.
    """
    scored = sorted(
        _CHUNKS,
        key=lambda chunk: _score(query, chunk[1]),
        reverse=True,
    )
    top = scored[:top_k]
    if not any(score for _, score in [(c[0], _score(query, c[1])) for c in top]):
        # Fallback — return both plan summaries
        return "\n\n".join(
            text for label, text in _CHUNKS if label.startswith("plan_")
        )
    return "\n\n".join(text for _, text in top)


def get_plan_comparison() -> str:
    """Return a side-by-side plan comparison string."""
    basic = KB["plans"]["Basic"]
    pro   = KB["plans"]["Pro"]
    return (
        f"BASIC ({basic['price']}): {basic['videos_per_month']}, "
        f"{basic['resolution']}, Captions: No, Support: {basic['support']}.\n"
        f"PRO ({pro['price']}): {pro['videos_per_month']}, "
        f"{pro['resolution']}, Captions: Yes, Support: {pro['support']}."
    )


def get_kb() -> Dict:
    """Return the full loaded KB (for plan recommender)."""
    return KB
