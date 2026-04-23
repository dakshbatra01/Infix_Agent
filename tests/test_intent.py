"""
Tests — Intent Classifier Node
"""
from __future__ import annotations

import os
import sys
import pytest
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Ensure project root is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from langchain_core.messages import HumanMessage
from agent.nodes.intent_classifier import intent_classifier_node


def _state(message: str, history=None):
    msgs = (history or []) + [HumanMessage(content=message)]
    return {
        "messages":          msgs,
        "intent":            "",
        "retrieved_context": "",
        "platform":          None,
        "posting_frequency": None,
        "plan_interest":     None,
        "pain_points":       [],
        "lead_name":         None,
        "lead_email":        None,
        "lead_platform":     None,
        "lead_captured":     False,
        "fit_scores":        None,
        "response":          "",
    }


def _has_api_key():
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    if provider == "groq":
        return bool(os.getenv("GROQ_API_KEY"))
    return bool(os.getenv("OPENAI_API_KEY"))


@pytest.mark.skipif(not _has_api_key(), reason="No API key for the selected provider")
class TestIntentClassifier:

    def test_greeting(self):
        result = intent_classifier_node(_state("Hey there!"))
        assert result["intent"] == "greeting"

    def test_product_inquiry_pricing(self):
        result = intent_classifier_node(_state("What are your pricing plans?"))
        assert result["intent"] in ("product_inquiry", "greeting")

    def test_product_inquiry_features(self):
        result = intent_classifier_node(_state("Does Pro include AI captions?"))
        assert result["intent"] == "product_inquiry"

    def test_objection(self):
        result = intent_classifier_node(_state("Why is Pro so expensive?"))
        assert result["intent"] in ("objection", "product_inquiry")

    def test_high_intent(self):
        result = intent_classifier_node(_state("I want to get Pro for my YouTube channel"))
        assert result["intent"] == "high_intent"

    def test_lead_capture_email(self):
        result = intent_classifier_node(_state("My email is john@gmail.com"))
        assert result["intent"] == "lead_capture"

    def test_platform_extraction(self):
        result = intent_classifier_node(_state("I post daily on YouTube"))
        assert result.get("platform") == "YouTube"
        assert result.get("posting_frequency") == "daily"


class TestIntentClassifierOffline:
    """Offline tests that don't require an API key — test the signal extractor."""

    def test_platform_youtube_extraction(self):
        from agent.nodes.intent_classifier import _extract_signals
        updates = {}
        _extract_signals("I post on YouTube every day", {}, updates)
        assert updates.get("platform") == "YouTube"
        assert updates.get("posting_frequency") == "daily"

    def test_platform_tiktok_extraction(self):
        from agent.nodes.intent_classifier import _extract_signals
        updates = {}
        _extract_signals("I use TikTok mainly", {}, updates)
        assert updates.get("platform") == "TikTok"

    def test_plan_interest_pro(self):
        from agent.nodes.intent_classifier import _extract_signals
        updates = {}
        _extract_signals("I want to try Pro plan", {}, updates)
        assert updates.get("plan_interest") == "Pro"

    def test_plan_interest_basic(self):
        from agent.nodes.intent_classifier import _extract_signals
        updates = {}
        _extract_signals("I'd like the Basic plan", {}, updates)
        assert updates.get("plan_interest") == "Basic"

    def test_no_overwrite_existing_platform(self):
        from agent.nodes.intent_classifier import _extract_signals
        state = {"platform": "YouTube"}
        updates = {}
        _extract_signals("I'm on Instagram actually", state, updates)
        # Should not overwrite already-set platform
        assert "platform" not in updates
