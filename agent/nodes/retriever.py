"""
Retriever Node
────────────────────────────────────────────────────────────────────────────
Queries the local JSON knowledge base and sets state["retrieved_context"]
with the top-k relevant snippets for the current user message.
"""
from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage

from agent.state import ConversationState
from knowledge_base.loader import get_plan_comparison, retrieve

logger = logging.getLogger(__name__)


def retriever_node(state: ConversationState) -> dict:
    messages = state.get("messages", [])
    intent   = state.get("intent", "product_inquiry")

    # Build the query from the latest user message
    latest_msg = ""
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            latest_msg = m.content
            break

    if not latest_msg:
        return {"retrieved_context": get_plan_comparison()}

    # Always include a plan comparison for high_intent queries
    if intent == "high_intent":
        context = get_plan_comparison() + "\n\n" + retrieve(latest_msg, top_k=2)
    else:
        context = retrieve(latest_msg, top_k=3)

    logger.info("Retriever returned %d chars of context", len(context))
    return {"retrieved_context": context}
