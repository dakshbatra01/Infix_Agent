"""
Tests — Lead Capture Flow (plan recommender + validator + tool)
"""
from __future__ import annotations

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.nodes.plan_recommender import plan_recommender_node
from agent.nodes.lead_validator import lead_validator_node
from agent.nodes.tool_node import tool_node
from agent.tools import mock_lead_capture, get_all_leads


# ── Helpers ───────────────────────────────────────────────────────────────────

def _base_state(**kwargs):
    state = {
        "messages":          [],
        "intent":            "product_inquiry",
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
    state.update(kwargs)
    return state


# ── Plan Recommender ──────────────────────────────────────────────────────────

class TestPlanRecommender:

    def test_returns_fit_scores(self):
        state  = _base_state(platform="YouTube", posting_frequency="daily")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        assert "Basic" in scores and "Pro" in scores

    def test_youtube_daily_favours_pro(self):
        state  = _base_state(platform="YouTube", posting_frequency="daily")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        assert scores["Pro"] > scores["Basic"]

    def test_monthly_low_volume_closer_to_basic(self):
        state  = _base_state(platform="LinkedIn", posting_frequency="monthly")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        # Pro shouldn't be overwhelmingly higher with low frequency
        assert scores["Pro"] - scores["Basic"] < 30

    def test_explicit_pro_interest_boosts_pro(self):
        state  = _base_state(plan_interest="Pro")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        assert scores["Pro"] >= scores["Basic"]

    def test_explicit_basic_interest_boosts_basic(self):
        state  = _base_state(plan_interest="Basic")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        assert scores["Basic"] >= scores["Pro"]

    def test_scores_clamped_0_100(self):
        state  = _base_state(platform="YouTube", posting_frequency="daily", plan_interest="Pro")
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        for v in scores.values():
            assert 0 <= v <= 100

    def test_no_signals_returns_neutral_ish(self):
        state  = _base_state()
        result = plan_recommender_node(state)
        scores = result["fit_scores"]
        assert 30 <= scores["Basic"] <= 70
        assert 30 <= scores["Pro"]   <= 70


# ── Lead Validator ────────────────────────────────────────────────────────────

class TestLeadValidator:

    def test_valid_lead_passes(self):
        state  = _base_state(lead_name="Jane", lead_email="jane@example.com", lead_platform="YouTube")
        result = lead_validator_node(state)
        assert result == {}   # no errors, empty dict means OK

    def test_missing_name_passes_silently(self):
        # Validator logs but doesn't raise — just returns {}
        state  = _base_state(lead_name=None, lead_email="j@e.com", lead_platform="TikTok")
        result = lead_validator_node(state)
        assert result == {}

    def test_invalid_email_passes_silently(self):
        state  = _base_state(lead_name="Bob", lead_email="not-an-email", lead_platform="YouTube")
        result = lead_validator_node(state)
        assert result == {}

    def test_valid_emails(self):
        import re
        from agent.nodes.lead_validator import _EMAIL_RE
        assert _EMAIL_RE.match("test@gmail.com")
        assert _EMAIL_RE.match("user.name+tag@sub.domain.co")
        assert not _EMAIL_RE.match("bad@")
        assert not _EMAIL_RE.match("@nodomain.com")
        assert not _EMAIL_RE.match("plaintext")


# ── mock_lead_capture Tool ────────────────────────────────────────────────────

class TestMockLeadCapture:

    def test_returns_success(self):
        result = mock_lead_capture("Alice", "alice@test.io", "Instagram")
        assert result["success"] is True

    def test_lead_data_present(self):
        result = mock_lead_capture("Bob", "bob@test.io", "TikTok")
        lead   = result["lead"]
        assert lead["name"]     == "Bob"
        assert lead["email"]    == "bob@test.io"
        assert lead["platform"] == "TikTok"
        assert lead["status"]   == "qualified"

    def test_email_lowercased(self):
        result = mock_lead_capture("Carl", "CARL@EXAMPLE.COM", "YouTube")
        assert result["lead"]["email"] == "carl@example.com"

    def test_lead_appended_to_store(self):
        before  = len(get_all_leads())
        mock_lead_capture("Dave", "dave@x.io", "LinkedIn")
        after   = len(get_all_leads())
        assert after == before + 1

    def test_message_in_result(self):
        result = mock_lead_capture("Eve", "eve@y.io", "Twitch")
        assert "captured successfully" in result["message"]


# ── Tool Node ─────────────────────────────────────────────────────────────────

class TestToolNode:

    def test_fires_and_sets_captured(self):
        state  = _base_state(
            lead_name="Frank",
            lead_email="frank@demo.com",
            lead_platform="YouTube",
            plan_interest="Pro",
            lead_captured=False,
        )
        result = tool_node(state)
        assert result.get("lead_captured") is True

    def test_does_not_fire_if_already_captured(self):
        state  = _base_state(
            lead_name="Grace",
            lead_email="grace@demo.com",
            lead_platform="TikTok",
            lead_captured=True,
        )
        result = tool_node(state)
        assert result == {}   # guard triggered, no update

    def test_does_not_fire_with_incomplete_slots(self):
        state  = _base_state(
            lead_name="Hank",
            lead_email=None,   # missing
            lead_platform="Instagram",
            lead_captured=False,
        )
        result = tool_node(state)
        assert not result.get("lead_captured")

    def test_response_contains_name(self):
        state  = _base_state(
            lead_name="Iris",
            lead_email="iris@test.com",
            lead_platform="YouTube",
            plan_interest="Pro",
            lead_captured=False,
        )
        result = tool_node(state)
        assert "Iris" in result.get("response", "")
