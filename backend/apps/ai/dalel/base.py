"""
Engine definition. Each Dalel engine supplies pure functions; `runtime.py` wires them to the
gateway, the engine runtime (queue `ai`), the budget and the AICall log.

  baseline(payload, actor) -> view     deterministic answer, always computed first, no network
  units(payload, baseline) -> [(unit_payload, unit_baseline)]   one gateway call per unit
  user_message(unit_payload, unit_baseline) -> str   per-request text (goes last, redacted)
  merge(unit_payload, unit_baseline, ai) -> unit view   AI answer folded into the baseline
  assemble(baseline, unit_views) -> view   the whole refined answer
  check(unit_payload, unit_baseline) -> callable(answer) raising ValueError on a bad answer
  confident(unit_payload, unit_baseline) -> bool   True = the baseline is enough, skip the model
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from apps.discovery.extraction import normalize

from ..schema import Schema

ENGINES: dict[str, "EngineDef"] = {}

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


@dataclass
class EngineDef:
    name: str
    schema: Schema
    baseline: Callable[[dict, Any], Any]
    user_message: Callable[[dict, Any], str]
    merge: Callable[[dict, Any, dict], Any]
    audience: str = "user"  # user | staff | internal (internal: server hooks only)
    permission: str = "ai.run"
    interactive: bool = True
    units: Callable[[dict, Any], list] = lambda payload, baseline: [(payload, baseline)]
    assemble: Callable[[Any, list], Any] = lambda baseline, views: views[0]
    check: Callable[[dict, Any], Callable | None] = lambda payload, baseline: None
    confident: Callable[[dict, Any], bool] = lambda payload, baseline: False
    max_text: int = 8000  # longest accepted free text (characters)


def define(**kw) -> EngineDef:
    d = EngineDef(**kw)
    ENGINES[d.name] = d
    return d


def numbers_in(text: str) -> set[str]:
    """Numbers written in a text, Arabic-Indic digits read as ASCII, commas removed."""
    return {n.replace(",", "") for n in _NUMBER.findall(normalize(text or ""))}


def no_new_numbers(source: str, *answer_texts: str) -> None:
    """Reject an answer that states a number the input never contained (invented price, date)."""
    extra = numbers_in(" ".join(answer_texts)) - numbers_in(source)
    if extra:
        raise ValueError(f"answer contains numbers not in the input: {sorted(extra)[:3]}")
