"""
Response Generator Node
────────────────────────────────────────────────────────────────────────────
The core LLM call. Reads ALL context from state and generates the assistant
response. Also appends an AIMessage to messages[] for memory.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from agent.llm import get_llm
from agent.state import ConversationState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "response_prompt.txt"
_RESPONSE_PROMPT = _PROMPT_PATH.read_text()



def _format_history(messages) -> str:
    lines = []
    for m in messages[:-1]:  # exclude latest (shown separately)
        role = "User" if isinstance(m, HumanMessage) else "Assistant"
        lines.append(f"{role}: {m.content}")
    return "\n".join(lines) if lines else "(start of conversation)"


def response_generator_node(state: ConversationState) -> dict:
    messages  = state.get("messages", [])
    intent    = state.get("intent", "product_inquiry")
    context   = state.get("retrieved_context", "")
    platform  = state.get("platform") or "not specified"
    freq      = state.get("posting_frequency") or "not specified"
    plan_int  = state.get("plan_interest") or "not specified"
    pain      = ", ".join(state.get("pain_points", [])) or "none mentioned"

    latest_msg = messages[-1].content if messages else ""
    history    = _format_history(messages)

    has_name     = "Yes" if state.get("lead_name") else "No"
    has_email    = "Yes" if state.get("lead_email") else "No"
    has_platform = "Yes" if state.get("lead_platform") else "No"

    prompt = _RESPONSE_PROMPT.format(
        retrieved_context=context or "No specific context retrieved.",
        platform=platform,
        posting_frequency=freq,
        plan_interest=plan_int,
        pain_points=pain,
        intent=intent,
        has_name=has_name,
        has_email=has_email,
        has_lead_platform=has_platform,
        history=history,
        message=latest_msg,
    )

    llm    = get_llm(temperature=0.7, max_tokens=300)
    result = llm.invoke([SystemMessage(content=prompt)])
    response_text = result.content.strip()

    logger.info("Response generated (%d chars)", len(response_text))

    return {
        "response": response_text,
        "messages": [AIMessage(content=response_text)],  # appended via add_messages
    }
