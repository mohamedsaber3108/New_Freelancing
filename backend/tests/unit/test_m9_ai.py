"""M9 unit: AI provider abstraction, deterministic fallback, refinement preserves structure."""

import pytest

from apps.ai import providers, refine

pytestmark = pytest.mark.unit


class TestProviderAbstraction:
    def test_default_provider_is_deterministic(self):
        p = providers.get_provider()
        assert p.name == "deterministic"
        assert p.available() is True

    def test_deterministic_complete_uses_context(self):
        p = providers.DeterministicProvider()
        out = p.complete("build an app", context={"skills": ["React"], "timeline": "6 weeks"})
        assert "React" in out and "6 weeks" in out

    def test_llm_provider_without_key_falls_back(self):
        llm = providers.LLMProvider()
        # No key configured in tests -> not available -> deterministic output.
        assert llm.available() is False
        out = llm.complete("hello", context={"goal": "ship a feature"})
        assert "ship a feature" in out

    def test_refine_preserves_deterministic_fallback(self):
        # With the deterministic provider, refine returns the given fallback text.
        out = providers.refine("EXACT DETERMINISTIC TEXT", prompt="improve this")
        assert out == "EXACT DETERMINISTIC TEXT"


class TestRefinementHooks:
    def test_refine_brief_keeps_structured_fields(self):
        brief = {"goal": "Build API", "skills": ["Python"], "budgetMax": 20000, "confidence": 90}
        out = refine.refine_brief(brief)
        # Structured extraction untouched; only an AI summary added.
        assert out["goal"] == "Build API"
        assert out["skills"] == ["Python"]
        assert out["confidence"] == 90
        assert "_aiSummary" in out

    def test_refine_match_reasons_keeps_score(self):
        candidate = {
            "score": 82.5,
            "why": ["Full skill match", "Available now"],
            "headline": "Senior dev",
        }
        out = refine.refine_match_reasons(candidate)
        assert out["score"] == 82.5
        assert out["why"] == ["Full skill match", "Available now"]
        assert "_aiNarrative" in out

    def test_refine_pricing_keeps_amounts(self):
        quote = {"total": 12000.0, "subtotal": 10000.0, "note": "Line-item pricing"}
        out = refine.refine_pricing_rationale(quote)
        assert out["total"] == 12000.0
        assert out["subtotal"] == 10000.0
        assert "_aiRationale" in out
