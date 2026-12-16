"""Engine routing. Adapter and model per engine are rows (AIEngineConfig), never code."""

from __future__ import annotations

# Every Dalel engine. The seed migration creates one deterministic, disabled row for each.
ENGINE_NAMES = (
    "brief.extract",
    "brief.clarify",
    "route.explain",
    "scope.blueprint",
    "match.explain",
    "proposal.draft",
    "contract.draft",
    "progress.digest",
    "dispute.summarise",
    "moderation.screen",
    "vetting.score",
    "meeting.recap",
)


def get_config(engine: str):
    """The engine's AIEngineConfig row, or an unsaved deterministic/disabled default."""
    from .models import AIEngineConfig

    row = AIEngineConfig.objects.filter(engine=engine).first()
    return row or AIEngineConfig(engine=engine)


def is_live(cfg) -> bool:
    """True only when a model would really be called for this engine."""
    return bool(cfg.enabled and cfg.adapter != "deterministic")
