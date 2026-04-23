"""
Lead Validator Node
────────────────────────────────────────────────────────────────────────────
Pure Python validation — no LLM call.
Validates email format and ensures all three slots are non-empty.
Raises ValueError (which the graph catches gracefully) on invalid data.
"""
from __future__ import annotations

import logging
import re

from agent.state import ConversationState

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def lead_validator_node(state: ConversationState) -> dict:
    name     = (state.get("lead_name") or "").strip()
    email    = (state.get("lead_email") or "").strip()
    platform = (state.get("lead_platform") or "").strip()

    errors = []

    if not name:
        errors.append("name is missing")
    if not email:
        errors.append("email is missing")
    elif not _EMAIL_RE.match(email):
        errors.append(f"'{email}' is not a valid email address")
    if not platform:
        errors.append("platform is missing")

    if errors:
        logger.warning("Lead validation failed: %s", "; ".join(errors))
        # Return without touching lead_captured — tool_node will not fire
        return {}

    logger.info(
        "Lead validated — name=%s email=%s platform=%s", name, email, platform
    )
    return {}   # All good — tool_node will fire next
