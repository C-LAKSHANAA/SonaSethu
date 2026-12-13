"""Keep the .env.example files in sync with the code (plan Task 5). Run from the repo root:

    python infra/scripts/check_env.py

Finds every environment variable the code reads (Python os.environ / os.getenv, TypeScript
process.env, docker compose ${VAR}, Render blueprint keys) and fails if one is not listed in any
.env.example. Reads files only; runs nothing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path.cwd()  # run from the repo root
EXAMPLES = (".env.example", "infra/.env.example", "services/agents/.env.example", "apps/web/.env.example")
SKIP_DIRS = {".git", "node_modules", ".next", "__pycache__", ".venv", "venv", "test-results", "playwright-report",
             ".pytest_cache", ".hypothesis", "dist", "build"}
# Set by the platform, the runtime or the tests, not by people
IGNORE = {"CI", "NODE_ENV", "PORT", "PATH", "HOME", "PYTHONPATH", "PYTHONHASHSEED", "SOURCE_DATE_EPOCH",
          "UPDATE_GOLDEN", "NEXT_TELEMETRY_DISABLED", "TZ", "LANG", "TERM", "USER", "PWD",
          "SONASETU_SKIP_DOTENV"}  # last one: a switch in B's tests, not configuration
IGNORE_PREFIXES = ("GITHUB_", "RUNNER_", "PYTEST_", "npm_")

PATTERNS = {
    ".py": [r"os\.environ\.get\(\s*[\"']([A-Z][A-Z0-9_]+)[\"']", r"os\.environ\[\s*[\"']([A-Z][A-Z0-9_]+)[\"']\s*\]",
            r"os\.getenv\(\s*[\"']([A-Z][A-Z0-9_]+)[\"']", r"os\.environ\.setdefault\(\s*[\"']([A-Z][A-Z0-9_]+)[\"']"],
    ".ts": [r"process\.env\.([A-Z][A-Z0-9_]+)", r"process\.env\[\s*[\"']([A-Z][A-Z0-9_]+)[\"']\s*\]"],
    ".tsx": [r"process\.env\.([A-Z][A-Z0-9_]+)"],
    ".mjs": [r"process\.env\.([A-Z][A-Z0-9_]+)"],
    ".js": [r"process\.env\.([A-Z][A-Z0-9_]+)"],
}
COMPOSE = [r"\$\{([A-Z][A-Z0-9_]+)(?::?[-?][^}]*)?\}"]
RENDER = [r"^\s*-\s*key:\s*([A-Z][A-Z0-9_]+)\s*$"]


def documented() -> set[str]:
    names: set[str] = set()
    for rel in EXAMPLES:
        p = ROOT / rel
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                m = re.match(r"\s*#?\s*([A-Z][A-Z0-9_]+)=", line)
                if m:
                    names.add(m.group(1))
    return names


def used() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if p.name == "check_env.py":
            continue
        if p.name in ("docker-compose.yml", "compose.yml"):
            pats = COMPOSE
        elif p.name == "render.yaml":
            pats = RENDER
        else:
            pats = PATTERNS.get(p.suffix, [])
        if not pats:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for pat in pats:
            for m in re.finditer(pat, text, flags=re.M):
                found.setdefault(m.group(1), set()).add(rel)
    return found


def main() -> int:
    docs = documented()
    missing = {k: v for k, v in used().items()
               if k not in docs and k not in IGNORE and not k.startswith(IGNORE_PREFIXES)}
    if missing:
        print("Environment variables read by the code but missing from every .env.example:")
        for k in sorted(missing):
            print(f"  {k:28} used in {', '.join(sorted(missing[k])[:3])}")
        print(f"Add them to one of: {', '.join(EXAMPLES)}")
        return 1
    print(f"OK: every environment variable the code reads is in a .env.example ({len(docs)} documented).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
