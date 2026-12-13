"""One end-to-end report from both runners (owner: D).

    python tests/e2e/report.py tests/e2e/results/api.xml tests/e2e/web/results/web.json

Prints a markdown table (also appended to $GITHUB_STEP_SUMMARY in CI), one row per scenario:
  FAIL     broken and not yet reported: fails CI
  KNOWN    broken, listed in known_failures.txt with where it was reported: does not fail CI
  FIXED    listed in known_failures.txt but passes now: delete the line
  PENDING  an endpoint it needs is not served yet (names the owner)
  SKIPPED  any other skip, with its reason
  PASS
Exit code 1 only if something is FAIL.
"""
from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def from_junit(path: Path) -> list[tuple[str, str, str]]:
    rows = []
    for case in ET.parse(path).getroot().iter("testcase"):
        name = f"{case.get('classname', '').split('.')[-1]}::{case.get('name')}"
        failed = case.find("failure") if case.find("failure") is not None else case.find("error")
        skipped = case.find("skipped")
        if failed is not None:
            msg = (failed.get("message") or failed.text or "").strip().splitlines()
            rows.append(("FAIL", name, msg[0][:220] if msg else ""))
        elif skipped is not None:
            reason = (skipped.get("message") or "").removeprefix("Skipped: ").strip()
            rows.append(("PENDING" if reason.startswith("PENDING") else "SKIPPED", name, reason[:220]))
        else:
            rows.append(("PASS", name, ""))
    return rows


def from_playwright(path: Path) -> list[tuple[str, str, str]]:
    rows = []

    def walk(suite: dict, prefix: str) -> None:
        for spec in suite.get("specs", []):
            for t in spec.get("tests", []):
                last = (t.get("results") or [{}])[-1]
                status = t.get("status") or last.get("status")
                reason = next((a.get("description", "") for a in t.get("annotations", []) if a.get("type") == "skip"), "")
                name = f"web::{spec['title']}"
                if status == "skipped":
                    rows.append(("PENDING" if reason.startswith("PENDING") else "SKIPPED", name, reason[:220]))
                elif status in ("expected", "flaky"):
                    rows.append(("PASS", name, "passed on retry" if status == "flaky" else ""))
                else:
                    err = (last.get("error") or {}).get("message", "")
                    rows.append(("FAIL", name, err.strip().splitlines()[0][:220] if err else status or ""))
        for child in suite.get("suites", []):
            walk(child, prefix)

    for suite in json.loads(path.read_text(encoding="utf-8")).get("suites", []):
        walk(suite, "")
    return rows


KNOWN_FILE = Path(__file__).with_name("known_failures.txt")


def known() -> dict[str, str]:
    out = {}
    if KNOWN_FILE.exists():
        for line in KNOWN_FILE.read_text(encoding="utf-8").splitlines():
            name, _, note = line.partition("#")
            if name.strip():
                out[name.strip()] = note.strip()
    return out


def main(paths: list[str]) -> int:
    rows: list[tuple[str, str, str]] = []
    for p in map(Path, paths):
        if not p.exists():
            rows.append(("FAIL", p.name, "result file missing: the runner did not finish"))
        elif p.suffix == ".xml":
            rows += from_junit(p)
        else:
            rows += from_playwright(p)
    listed = known()
    for i, (status, name, detail) in enumerate(rows):
        if name in listed and status == "FAIL":
            rows[i] = ("KNOWN", name, f"{listed[name]}: {detail}")
        elif name in listed and status == "PASS":
            rows[i] = ("FIXED", name, f"passes now: delete it from known_failures.txt ({listed[name]})")
    order = {"FAIL": 0, "FIXED": 1, "KNOWN": 2, "PENDING": 3, "SKIPPED": 4, "PASS": 5}
    rows.sort(key=lambda r: (order[r[0]], r[1]))
    counts = {k: sum(1 for r in rows if r[0] == k) for k in order}
    out = ["## SonaSetu end-to-end", "",
           " · ".join(f"**{k}** {v}" for k, v in counts.items() if v) or "no scenarios ran", "",
           "| Result | Scenario | Detail |", "|---|---|---|"]
    out += [f"| {s} | `{n}` | {d.replace('|', '/')} |" for s, n, d in rows]
    text = "\n".join(out) + "\n"
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(text)
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
