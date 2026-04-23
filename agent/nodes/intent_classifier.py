"""
Intent Classifier Node
────────────────────────────────────────────────────────────────────────────
Reads the latest user message + conversation history and sets state["intent"]
to one of: greeting | chitchat | product_inquiry | objection | high_intent | lead_capture
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import get_llm
from agent.state import ConversationState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "intent_prompt.txt"
_INTENT_PROMPT = _PROMPT_PATH.read_text()

_VALID_INTENTS = {
    "greeting", "chitchat", "product_inquiry",
    "objection", "high_intent", "lead_capture",
}



def _format_history(state: ConversationState) -> str:
    msgs = state.get("messages", [])
    if not msgs:
        return "(no history)"
    lines = []
    for m in msgs[:-1]:  # exclude the latest — that's in {message}
        role = "User" if isinstance(m, HumanMessage) else "Assistant"
        lines.append(f"{role}: {m.content}")
    return "\n".join(lines) if lines else "(no prior history)"


def intent_classifier_node(state: ConversationState) -> dict:
    messages = state.get("messages", [])
    if not messages:
        return {"intent": "greeting"}

    latest = messages[-1].content
    history = _format_history(state)

    prompt = _INTENT_PROMPT.format(history=history, message=latest)

    llm = get_llm(temperature=0, max_tokens=10)
    result = llm.invoke([SystemMessage(content=prompt)])
    raw = result.content.strip().lower().split()[0] if result.content.strip() else ""

    intent = raw if raw in _VALID_INTENTS else "product_inquiry"
    logger.info("Intent classified: %s (raw='%s')", intent, raw)

    # Also extract & remember platform / frequency signals from the message
    updates: dict = {"intent": intent}
    _extract_signals(latest, state, updates)
    return updates


def _extract_signals(message: str, state: ConversationState, updates: dict) -> None:
    """Quick regex-free heuristic to capture platform + frequency signals."""
    msg = message.lower()

    # Platform hints
    if state.get("platform") is None:
        for kw, val in [
            ("youtube", "YouTube"), ("yt", "YouTube"),
            ("instagram", "Instagram"), ("insta", "Instagram"),
            ("tiktok", "TikTok"), ("tik tok", "TikTok"),
            ("linkedin", "LinkedIn"),
            ("twitch", "Twitch"),
        ]:
            if kw in msg:
                updates["platform"] = val
                break

    # Posting frequency hints
    if state.get("posting_frequency") is None:
        if "daily" in msg or "every day" in msg:
            updates["posting_frequency"] = "daily"
        elif "multiple" in msg or "few times" in msg or "3x" in msg or "4x" in msg:
            updates["posting_frequency"] = "multiple_per_week"
        elif "weekly" in msg or "once a week" in msg:
            updates["posting_frequency"] = "weekly"
        elif "monthly" in msg or "once a month" in msg:
            updates["posting_frequency"] = "monthly"

    # Plan interest hints
    if "pro" in msg and ("want" in msg or "like" in msg or "try" in msg or "get" in msg):
        updates["plan_interest"] = "Pro"
    elif "basic" in msg and ("want" in msg or "like" in msg or "try" in msg or "get" in msg):
        updates["plan_interest"] = "Basic"
