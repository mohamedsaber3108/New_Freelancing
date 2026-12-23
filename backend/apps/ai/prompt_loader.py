"""
Versioned prompt files: `apps/ai/prompts/<engine>/vN.md`, with `_shared.md` in front of each.

A prompt change is a new file (v2.md), never an edit of a released one, and needs an eval run
(see apps/ai/evals). The loaded text has no dates and no user data, so it is the stable prefix
that provider prompt caching can reuse; per-request content goes in the user message.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent / "prompts"
_VERSION = re.compile(r"^v\d{1,3}$")
_ENGINE = re.compile(r"^[a-z]+\.[a-z]+$")


class PromptNotFound(Exception):
    pass


@lru_cache(maxsize=64)
def load(engine: str, version: str = "v1") -> str:
    """System prompt = shared rules + the engine's task section (eval notes are left out)."""
    if not _ENGINE.match(engine) or not _VERSION.match(version):
        raise PromptNotFound(f"{engine} {version}")
    path = DIR / engine / f"{version}.md"
    if not path.is_file():
        raise PromptNotFound(f"{engine} {version}")
    body = path.read_text(encoding="utf-8")
    body = body.split("## Eval notes")[0]
    start = body.find("## System")
    if start >= 0:
        body = body[body.index("\n", start) + 1 :]
    shared = (DIR / "_shared.md").read_text(encoding="utf-8").strip()
    return f"{shared}\n\n{body.strip()}\n"


def versions(engine: str) -> list[str]:
    if not _ENGINE.match(engine):
        return []
    return sorted(p.stem for p in (DIR / engine).glob("v*.md"))
