"""SonaSetu prompts and message templates (code side owned by Person B,
wording owned by Person D).

Layout:
  agents/_common.md          rules every agent carries
  agents/<agent>.md          role, goal and instructions per agent (paste into Lyzr Studio)
  messages/<lang>.yaml       user-facing message templates (en-IN, hi-IN, kn-IN)

Templates use ``str.format`` placeholders. A key missing in hi/kn falls back
to English so a reply is never empty. Values passed in are already formatted
by code (grams, rupees); templates never do arithmetic.
"""
from __future__ import annotations

import string
from functools import lru_cache
from pathlib import Path

import yaml

PROMPTS_VERSION = "2026-12-13.1"
_ROOT = Path(__file__).resolve().parent
LANGUAGES = ("en-IN", "hi-IN", "kn-IN")


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:      # a missing value never crashes a reply
        return "-"


@lru_cache(maxsize=None)
def _messages(language: str) -> dict[str, str]:
    path = _ROOT / "messages" / f"{language}.yaml"
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(k): str(v) for k, v in data.items() if not str(k).startswith("_")}


def message(key: str, language: str = "en-IN", **values: object) -> str:
    """Render template ``key`` in ``language`` (falls back to English)."""
    template = _messages(language).get(key) or _messages("en-IN").get(key)
    if template is None:
        raise KeyError(f"no message template {key!r}")
    return string.Formatter().vformat(template, (), _SafeDict(values)).strip()


def message_keys(language: str = "en-IN") -> set[str]:
    return set(_messages(language))


@lru_cache(maxsize=None)
def agent_instructions(agent: str) -> str:
    """Common rules + the agent's own instructions, as one text."""
    common = (_ROOT / "agents" / "_common.md").read_text(encoding="utf-8")
    own = (_ROOT / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    return f"{own.strip()}\n\n{common.strip()}\n"
