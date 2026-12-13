"""Build the native-speaker review sheet for Hindi and Kannada wording (owner: D; plan Task 7).

    python docs/language-review/make_sheet.py

Reads B's message catalogues (packages/prompts/sonasetu_prompts/messages/*.yaml) and D's PDF labels
(services/ledger/app/documents/labels.py) and writes review.csv next to this file. Open it in Excel or
Google Sheets. Reviewers fill the last four columns (suggested hindi, suggested kannada, reviewer,
verdict); B applies the message changes, D the label changes. For lines with no Hindi yet, the
"suggested hindi" column starts with D's draft (hindi_drafts.yaml), marked for review.

Automatic checks in the "auto_check" column, before any human looks:
  MISSING      no translation yet: users see the English fallback
  PLACEHOLDER  {placeholders} differ from the English, which breaks or garbles the message at runtime
  NUMBER       a digit in the English example is missing or changed in the translation
Reads files only; changes nothing.
"""
from __future__ import annotations

import ast
import csv
import re
from pathlib import Path

import yaml

ROOT = Path.cwd()
MESSAGES = ROOT / "packages" / "prompts" / "sonasetu_prompts" / "messages"
LABELS = ROOT / "services" / "ledger" / "app" / "documents" / "labels.py"
OUT = Path(__file__).with_name("review.csv")
DRAFTS = Path(__file__).with_name("hindi_drafts.yaml")
PLACEHOLDER = re.compile(r"\{[a-z_]+\}")
DIGITS = re.compile(r"\d+(?:[.,]\d+)*")


def flat(d: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(flat(v, key))
        elif not key.startswith("_"):
            out[key] = str(v)
    return out


def checks(en: str, tr: str | None) -> str:
    if not tr:
        return "MISSING"
    problems = []
    if sorted(PLACEHOLDER.findall(en)) != sorted(PLACEHOLDER.findall(tr)):
        problems.append(f"PLACEHOLDER en={sorted(set(PLACEHOLDER.findall(en)))} vs {sorted(set(PLACEHOLDER.findall(tr)))}")
    if [d for d in DIGITS.findall(PLACEHOLDER.sub("", en)) if d not in tr]:
        problems.append("NUMBER")
    return "; ".join(problems) or "ok"


def message_rows() -> list[dict[str, str]]:
    cat = {lang: flat(yaml.safe_load((MESSAGES / f"{lang}.yaml").read_text(encoding="utf-8")) or {})
           for lang in ("en-IN", "hi-IN", "kn-IN")}
    drafts = yaml.safe_load(DRAFTS.read_text(encoding="utf-8")) if DRAFTS.exists() else {}
    rows = []
    for key, en in cat["en-IN"].items():
        hi, kn = cat["hi-IN"].get(key), cat["kn-IN"].get(key)
        draft = "" if hi else drafts.get(key, "")
        auto = f"hi: {checks(en, hi)} | kn: {checks(en, kn)}"
        if draft:
            auto += f" | D's Hindi draft: {checks(en, draft)}"
        rows.append({"source": "B messages", "key": key, "english": en, "hindi": hi or "", "kannada": kn or "",
                     "auto_check": auto, "suggested hindi": f"[D draft, review] {draft}" if draft else "",
                     "suggested kannada": "", "reviewer": "", "verdict (ok / change)": ""})
    return rows


def label_rows() -> list[dict[str, str]]:
    tree = ast.parse(LABELS.read_text(encoding="utf-8"))
    rows = []
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name, value = node.target.id, node.value
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
        else:
            continue
        if not isinstance(value, ast.Dict):
            continue
        for k, v in zip(value.keys, value.values):
            en, hi = ast.literal_eval(v)
            rows.append({"source": f"D PDF labels ({name})", "key": ast.literal_eval(k), "english": en, "hindi": hi,
                         "kannada": "(PDFs are English + Hindi)", "auto_check": f"hi: {checks(en, hi)}",
                         "suggested hindi": "", "suggested kannada": "", "reviewer": "", "verdict (ok / change)": ""})
    return rows


def main() -> None:
    rows = message_rows() + label_rows()
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:  # BOM so Excel shows Devanagari and Kannada
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    flagged = sum(1 for r in rows if "MISSING" in r["auto_check"] or "PLACEHOLDER" in r["auto_check"] or "NUMBER" in r["auto_check"])
    print(f"wrote {OUT}: {len(rows)} rows, {flagged} with an automatic flag")


if __name__ == "__main__":
    main()
