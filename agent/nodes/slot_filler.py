"""
Slot Filler Node
────────────────────────────────────────────────────────────────────────────
Uses an LLM to extract {name, email, platform, frequency, interest, pain_points}
from the latest user message and history.
Updates state slots (lead capture) and signals (plan fit) in-place.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import get_llm
from agent.state import ConversationState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "slot_prompt.txt"
_SLOT_PROMPT  = _PROMPT_PATH.read_text()


def _format_history(messages) -> str:
    lines = []
    # Take last 5 messages for context
    for m in messages[-5:-1]:
        role = "User" if isinstance(m, HumanMessage) else "Assistant"
        lines.append(f"{role}: {m.content}")
    return "\n".join(lines) if lines else "(no prior history)"


def slot_filler_node(state: ConversationState) -> dict:
    messages = state.get("messages", [])
    if not messages:
        return {}

    latest_msg = messages[-1].content
    history    = _format_history(messages)

    prompt = _SLOT_PROMPT.format(history=history, message=latest_msg)
    llm    = get_llm(temperature=0, max_tokens=250)

    try:
        result   = llm.invoke([SystemMessage(content=prompt)])
        raw_text = result.content.strip()

        # Extract JSON even if wrapped in code fences
        json_match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON found in LLM response")

        extracted = json.loads(json_match.group())
    except Exception as e:
        logger.warning("Slot extraction failed: %s", e)
        extracted = {}

    updates: dict = {}

    # 1. Lead Capture Slots (Only fill if missing)
    if not state.get("lead_name") and extracted.get("name"):
        updates["lead_name"] = extracted["name"].strip()
        logger.info("Slot filled — lead_name: %s", updates["lead_name"])

    if not state.get("lead_email") and extracted.get("email"):
        updates["lead_email"] = extracted["email"].strip().lower()
        logger.info("Slot filled — lead_email: %s", updates["lead_email"])

    if not state.get("lead_platform") and extracted.get("platform"):
        updates["lead_platform"] = extracted["platform"].strip()
        logger.info("Slot filled — lead_platform: %s", updates["lead_platform"])

    # 2. Fit Signals (Always update to reflect latest context if found)
    if extracted.get("platform"):
        updates["platform"] = extracted["platform"].strip()
        logger.info("Signal updated — platform: %s", updates["platform"])

    if extracted.get("frequency"):
        updates["posting_frequency"] = extracted["frequency"].strip()
        logger.info("Signal updated — posting_frequency: %s", updates["posting_frequency"])

    if extracted.get("interest"):
        updates["plan_interest"] = extracted["interest"].strip()
        logger.info("Signal updated — plan_interest: %s", updates["plan_interest"])

    if extracted.get("pain_points"):
        current_points = set(state.get("pain_points") or [])
        new_points = set(extracted["pain_points"])
        updates["pain_points"] = list(current_points | new_points)
        logger.info("Signals updated — pain_points: %s", updates["pain_points"])

    return updates
