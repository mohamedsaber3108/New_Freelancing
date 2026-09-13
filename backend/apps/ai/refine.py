"""
Optional AI refinement hooks over the deterministic engines (M4/M5/M6).

Each function takes a deterministic result dict and returns it with prose fields optionally
improved by the AI provider. The STRUCTURED data (scores, amounts, reasons, IDs) is never
changed — only human-readable summaries. If no provider is configured, the input is returned
unchanged. This enforces the locked decision: AI enhances, it is never the sole source of truth.
"""

from __future__ import annotations

from . import providers


def refine_brief(brief: dict) -> dict:
    """Improve the brief's clarification prose; keep all extracted fields intact."""
    if not brief:
        return brief
    goal = brief.get("goal", "")
    context = {
        "goal": goal,
        "skills": brief.get("skills", []),
        "timeline": brief.get("timeline", ""),
        "budget": brief.get("budgetMax"),
    }
    # Only refine a summary-style field; never touch structured extraction.
    summary = providers.refine(goal, prompt=f"Summarize the client goal: {goal}", context=context)
    out = dict(brief)
    out["_aiSummary"] = summary
    return out


def refine_match_reasons(candidate: dict) -> dict:
    """Add an AI narrative over the deterministic match reasons; keep score + reasons intact."""
    if not candidate:
        return candidate
    why = candidate.get("why", [])
    if not why:
        return candidate
    narrative = providers.refine(
        "; ".join(why),
        prompt="Explain why this candidate fits, in one sentence.",
        context={"goal": candidate.get("headline", "")},
    )
    out = dict(candidate)
    out["_aiNarrative"] = narrative
    return out


def refine_pricing_rationale(quote: dict) -> dict:
    """Add a plain-language pricing explanation; keep all amounts/lines intact."""
    if not quote:
        return quote
    note = quote.get("note", "")
    rationale = providers.refine(
        note,
        prompt="Explain this quote to the client in one friendly sentence.",
        context={"budget": quote.get("total")},
    )
    out = dict(quote)
    out["_aiRationale"] = rationale
    return out
