"""
Optional Langfuse tracing (Spec 05 task 8). Off unless `LANGFUSE_ENABLED=true` AND the
`langfuse` package is installed (it is not a project dependency). The local `AICall` table is
always the record; this hook only forwards the same metadata, never raw input or output.
"""

from __future__ import annotations

import logging

from django.conf import settings

logger = logging.getLogger("usam")
_warned = False


def trace(call) -> None:
    global _warned
    if not getattr(settings, "LANGFUSE_ENABLED", False):
        return
    try:
        from langfuse import Langfuse  # type: ignore[import-not-found]

        Langfuse().trace(
            id=call.trace_id or None,
            name=f"{call.engine}",
            metadata={
                "purpose": call.purpose,
                "model": call.model,
                "prompt_version": call.prompt_version,
                "outcome": call.outcome,
                "tokens_in": call.tokens_in,
                "tokens_out": call.tokens_out,
                "tokens_cached": call.tokens_cached,
                "cost_usd": str(call.cost_usd),
                "latency_ms": call.latency_ms,
            },
        )
    except ImportError:
        if not _warned:
            _warned = True
            logger.warning("LANGFUSE_ENABLED is set but the langfuse package is not installed")
    except Exception:  # noqa: BLE001 - tracing must never break a call
        logger.warning("langfuse trace failed")
