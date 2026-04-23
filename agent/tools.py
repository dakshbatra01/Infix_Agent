"""
mock_lead_capture — the one tool the agent calls after collecting all 3 slots.
In production this would write to a CRM, fire a webhook, or send an email.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory lead log (for demo / testing)
# ---------------------------------------------------------------------------
_captured_leads: list[Dict[str, Any]] = []


def mock_lead_capture(name: str, email: str, platform: str) -> Dict[str, Any]:
    """
    Simulate a CRM lead-capture call.

    Parameters
    ----------
    name     : Full name provided by the user
    email    : Email address (already validated by LeadValidator node)
    platform : Creator platform (YouTube, Instagram, TikTok, etc.)

    Returns
    -------
    dict with keys: success, lead, message
    """
    lead = {
        "name": name.strip(),
        "email": email.strip().lower(),
        "platform": platform.strip(),
        "captured_at": datetime.now(tz=timezone.utc).isoformat(),
        "status": "qualified",
        "source": "AutoStream Assistant",
    }

    _captured_leads.append(lead)

    print(f"Lead captured successfully: {name}, {email}, {platform}")

    return {
        "success": True,
        "lead": lead,
        "message": (
            f"Lead for {lead['name']} ({lead['email']}) captured successfully! "
            f"Platform: {lead['platform']}."
        ),
    }


def get_all_leads() -> list[Dict[str, Any]]:
    """Return all leads captured in this session (for the /leads debug endpoint)."""
    return _captured_leads
