"""Run the YAML regression conversations and print a pass/fail table.

    .venv\\Scripts\\python scripts\\run_regression.py            # all cases
    .venv\\Scripts\\python scripts\\run_regression.py hi-        # only ids starting with hi-

Everything runs in-process with the mock ledger, local LLM templates and
mock speech: no network, no credentials, no cost.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT.parent.parent / "packages" / "prompts")]
for key in ("LEDGER_BASE_URL", "AGENT_TOKEN", "LYZR_API_KEY", "SARVAM_API_KEY", "WHATSAPP_TOKEN",
            "WHATSAPP_PHONE_ID", "TELEGRAM_BOT_TOKEN", "AGENTS_INTERNAL_TOKEN", "SCHEDULER_ENABLED"):
    os.environ.pop(key, None)          # force mock mode whatever is in .env or the shell
os.environ["SIMULATOR_ENABLED"] = "1"
os.environ["WHATSAPP_APP_SECRET"] = "regression-local-secret"   # signs webhook steps only
os.environ["SONASETU_SKIP_DOTENV"] = "1"   # never read a real .env in tests
os.environ.setdefault("USE_MOCK_LEDGER", "1")


def main() -> int:
    import logging
    logging.disable(logging.CRITICAL)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    from fastapi.testclient import TestClient

    from app.main import app
    from tests.regression.runner import load_cases, run_case

    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    cases = [c for c in load_cases() if c["id"].startswith(prefix)]
    passed = 0
    for case in cases:
        with TestClient(app) as client:
            failures = run_case(client, case)
        mark = "PASS" if not failures else "FAIL"
        passed += not failures
        print(f"{mark}  {case['id']:<32} {case['description']}")
        for f in failures:
            print(f"        - {f}")
    print(f"\n{passed}/{len(cases)} regression cases passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
