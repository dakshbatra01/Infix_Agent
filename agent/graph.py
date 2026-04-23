"""
AutoStream Agent — LangGraph StateGraph
────────────────────────────────────────────────────────────────────────────
Defines the full agent workflow as a directed state graph.
"""
from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from agent.nodes.intent_classifier import intent_classifier_node
from agent.nodes.lead_validator import lead_validator_node
from agent.nodes.plan_recommender import plan_recommender_node
from agent.nodes.response_generator import response_generator_node
from agent.nodes.retriever import retriever_node
from agent.nodes.slot_filler import slot_filler_node
from agent.nodes.tool_node import tool_node
from agent.state import ConversationState

load_dotenv()
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Routing functions
# ──────────────────────────────────────────────────────────────────────────────

def _is_lead_ready(state: ConversationState) -> bool:
    """Check if we have all lead capture slots but haven't fired the tool yet."""
    return bool(
        state.get("lead_name")
        and state.get("lead_email")
        and state.get("lead_platform")
        and not state.get("lead_captured", False)
    )


def route_after_intent(state: ConversationState) -> str:
    """
    After intent_classifier:
    - Greetings / Chitchat → Go to generator
    - Product Inquiry / Objection / High Intent / Lead Capture → Extract signals/slots first
    """
    intent = state.get("intent", "product_inquiry")
    if intent in ("greeting", "chitchat"):
        return "response_generator"
    
    # All other intents likely contain information to extract or need KB context
    return "retriever"


def route_after_retrieval(state: ConversationState) -> str:
    """After retriever: Always run slot_filler to extract signals/slots."""
    return "slot_filler"


def route_after_slot_filler(state: ConversationState) -> str:
    """After slot_filler: Run plan_recommender to update fit scores."""
    return "plan_recommender"


def route_after_recommender(state: ConversationState) -> str:
    """After plan_recommender: Go to response_generator."""
    return "response_generator"


def route_after_response(state: ConversationState) -> str:
    """Final routing after agent generates response text."""
    if _is_lead_ready(state):
        return "lead_validator"
    return END


# ──────────────────────────────────────────────────────────────────────────────
# Graph factory
# ──────────────────────────────────────────────────────────────────────────────

def create_graph(checkpointer=None):
    if checkpointer is None:
        checkpointer = MemorySaver()

    workflow = StateGraph(ConversationState)

    # ── Register nodes ────────────────────────────────────────────────────────
    workflow.add_node("intent_classifier",  intent_classifier_node)
    workflow.add_node("retriever",          retriever_node)
    workflow.add_node("slot_filler",        slot_filler_node)
    workflow.add_node("plan_recommender",   plan_recommender_node)
    workflow.add_node("response_generator", response_generator_node)
    workflow.add_node("lead_validator",     lead_validator_node)
    workflow.add_node("tool_node",          tool_node)

    # ── Entry point ───────────────────────────────────────────────────────────
    workflow.set_entry_point("intent_classifier")

    # ── Edges ─────────────────────────────────────────────────────────────────
    
    # intent_classifier -> retriever OR response_generator
    workflow.add_conditional_edges(
        "intent_classifier",
        route_after_intent,
        {
            "retriever":          "retriever",
            "response_generator": "response_generator",
        },
    )

    # retriever -> slot_filler
    workflow.add_edge("retriever", "slot_filler")

    # slot_filler -> plan_recommender
    workflow.add_edge("slot_filler", "plan_recommender")

    # plan_recommender -> response_generator
    workflow.add_edge("plan_recommender", "response_generator")

    # response_generator -> lead_validator OR END
    workflow.add_conditional_edges(
        "response_generator",
        route_after_response,
        {
            "lead_validator":  "lead_validator",
            END:               END,
        },
    )

    # lead_validator → tool_node → END
    workflow.add_edge("lead_validator", "tool_node")
    workflow.add_edge("tool_node",      END)

    return workflow.compile(checkpointer=checkpointer)


def make_initial_state() -> dict:
    return {
        "messages":         [],
        "intent":           "greeting",
        "retrieved_context": "",
        "platform":         None,
        "posting_frequency": None,
        "plan_interest":    None,
        "pain_points":      [],
        "lead_name":        None,
        "lead_email":       None,
        "lead_platform":    None,
        "lead_captured":    False,
        "fit_scores":       None,
        "response":         "",
    }
