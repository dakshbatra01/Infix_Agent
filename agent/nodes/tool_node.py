"""
Tool Node
────────────────────────────────────────────────────────────────────────────
Calls mock_lead_capture() with the validated slots.
Sets lead_captured = True to prevent double-firing.
Appends a confirmation AIMessage to the chat history.
"""
from __future__ import annotations

import logging

from langchain_core.messages import AIMessage

from agent.state import ConversationState
from agent.tools import mock_lead_capture

logger = logging.getLogger(__name__)


def tool_node(state: ConversationState) -> dict:
    name     = (state.get("lead_name") or "").strip()
    email    = (state.get("lead_email") or "").strip()
    platform = (state.get("lead_platform") or "").strip()

    if state.get("lead_captured"):
        logger.warning("tool_node reached but lead already captured — skipping.")
        return {}

    if not (name and email and platform):
        logger.error("tool_node reached with incomplete slots — name=%s email=%s platform=%s", name, email, platform)
        return {}

    result = mock_lead_capture(name=name, email=email, platform=platform)

    if result["success"]:
        plan = state.get("plan_interest") or "Pro"
        confirmation = (
            f"You're all set, {name}! I've registered your interest in AutoStream {plan}. "
            f"We'll send a confirmation and your free trial access to **{email}** shortly.\n\n"
            f"In the meantime, you can explore AutoStream at autostream.io. "
            f"Is there anything else I can help you with?"
        )
        logger.info("Lead capture successful for %s", email)
        return {
            "lead_captured": True,
            "response": confirmation,
            "messages": [AIMessage(content=confirmation)],
        }
    else:
        error_msg = "I ran into a small issue registering your details. Please try again in a moment."
        return {
            "response": error_msg,
            "messages": [AIMessage(content=error_msg)],
        }
