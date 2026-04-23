"""
ConversationState — the single source of truth flowing through every LangGraph node.
"""
from __future__ import annotations

from typing import Annotated, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ConversationState(TypedDict):
    # ── Chat history ──────────────────────────────────────────────────────────
    # add_messages reducer: new messages are appended (not overwritten) each turn
    messages: Annotated[List[BaseMessage], add_messages]

    # ── Routing / RAG ─────────────────────────────────────────────────────────
    intent: str                     # greeting | product_inquiry | objection |
                                    # high_intent | lead_capture | chitchat
    retrieved_context: str          # RAG snippets injected into response prompt

    # ── User signals (remembered across turns) ────────────────────────────────
    platform: Optional[str]         # YouTube | Instagram | TikTok | LinkedIn | Twitch
    posting_frequency: Optional[str]  # daily | multiple_per_week | weekly | monthly
    plan_interest: Optional[str]    # Basic | Pro
    pain_points: List[str]          # remembered objections / concerns

    # ── Lead capture slots ────────────────────────────────────────────────────
    lead_name: Optional[str]
    lead_email: Optional[str]
    lead_platform: Optional[str]    # may differ from signal platform — explicit ask
    lead_captured: bool             # guard flag — tool fires exactly once

    # ── Plan recommendation ───────────────────────────────────────────────────
    fit_scores: Optional[Dict[str, int]]   # {"Basic": 62, "Pro": 94}

    # ── Final output for this turn ────────────────────────────────────────────
    response: str
