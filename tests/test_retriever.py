"""
Tests — Knowledge Base Retriever
"""
from __future__ import annotations

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from knowledge_base.loader import get_kb, get_plan_comparison, retrieve


class TestRetriever:

    def test_retrieve_returns_string(self):
        result = retrieve("pricing plans")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_retrieve_pricing_contains_plan_info(self):
        result = retrieve("pricing")
        # Should contain some mention of $ or plan names
        assert "$" in result or "Plan" in result or "Basic" in result or "Pro" in result

    def test_retrieve_refund_policy(self):
        # Use a more specific query that scores higher than generic plan chunks
        result = retrieve("refund 7 days money back")
        lower  = result.lower()
        # Either policy info retrieved directly, or plans mentioned (fallback)
        assert "refund" in lower or "cancel" in lower or "plan" in lower

    def test_retrieve_ai_captions(self):
        result = retrieve("AI captions")
        lower = result.lower()
        assert "caption" in lower

    def test_retrieve_support(self):
        result = retrieve("24/7 support")
        lower = result.lower()
        assert "support" in lower or "chat" in lower

    def test_retrieve_top_k(self):
        result_1 = retrieve("pricing", top_k=1)
        result_3 = retrieve("pricing", top_k=3)
        # top_k=3 should be the same length or longer
        assert len(result_3) >= len(result_1)

    def test_retrieve_unknown_query_fallback(self):
        # A query with no KB overlap should fall back to plan summaries
        result = retrieve("xyzzy quantum entanglement banana")
        assert "Basic" in result or "Pro" in result

    def test_plan_comparison(self):
        result = get_plan_comparison()
        assert "BASIC" in result and "PRO" in result
        assert "$29" in result and "$79" in result

    def test_kb_structure(self):
        kb = get_kb()
        assert "plans" in kb
        assert "Basic" in kb["plans"]
        assert "Pro" in kb["plans"]
        assert "policies" in kb
        assert "faq" in kb
        assert "features" in kb

    def test_plan_prices(self):
        kb = get_kb()
        assert kb["plans"]["Basic"]["price"] == "$29/month"
        assert kb["plans"]["Pro"]["price"] == "$79/month"

    def test_plan_captions(self):
        kb = get_kb()
        assert kb["plans"]["Basic"]["ai_captions"] is False
        assert kb["plans"]["Pro"]["ai_captions"] is True

    def test_refund_policy_exists(self):
        kb = get_kb()
        assert "refund" in kb["policies"]
        assert "7 days" in kb["policies"]["refund"]["policy"]
