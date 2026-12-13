"""Intake schema, parser, number extraction and the labelled accuracy set."""
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from app.intake.numbers import NumberParseError, parse_quantity, tokenize
from app.intake.parser import parse
from app.intake.readback import grams, percent_from_bp, rupees, spoken_digits
from app.intake.schemas import IntakeResult

CASES = yaml.safe_load((Path(__file__).parent.parent / "fixtures" / "intake_sentences.yaml").read_text("utf-8"))


def test_schema_is_strict():
    ok = IntakeResult(intent="WEIGHT_READING", job_ref="J-1042", weight_mg=95200, purity_ppt=916,
                      language="hi-IN", confidence=0.9, needs_clarification=False)
    assert ok.weight_mg == 95200
    with pytest.raises(ValidationError):
        IntakeResult(intent="APPROVE", language="en-IN", confidence=1, needs_clarification=False)
    with pytest.raises(ValidationError):    # floats are never accepted for gold
        IntakeResult(intent="WEIGHT_READING", weight_mg=95.2, language="en-IN", confidence=1,
                     needs_clarification=False)
    with pytest.raises(ValidationError):    # unknown extra field
        IntakeResult(intent="OTHER", language="en-IN", confidence=1, needs_clarification=False, approve=True)
    with pytest.raises(ValidationError):
        IntakeResult(intent="OTHER", job_ref="1042", language="en-IN", confidence=1, needs_clarification=False)


@pytest.mark.parametrize("text,milli", [
    ("sau", 100_000), ("ek sau pachanve", 195_000), ("one hundred twenty two", 122_000),
    ("ninety five point two", 95_200), ("95.2", 95_200), ("saade nau", 9_500), ("dhai", 2_500),
    ("eradu vare", 2_500), ("ippattaidu", 25_000), ("eradu nooru", 200_000), ("पचानवे दशमलव दो", 95_200),
    ("२२", 22_000), ("೯೫.೨", 95_200), ("1,00,000", 100_000_000),
])
def test_number_words(text, milli):
    assert parse_quantity(tokenize(text)).milli == milli


@pytest.mark.parametrize("text", ["two two", "do teen", "point", "sau sau sau"])
def test_ambiguous_numbers_rejected(text):
    with pytest.raises(NumberParseError):
        parse_quantity(tokenize(text))


def test_no_float_anywhere_in_conversion():
    r = parse("J-1042 0.001 gram").result
    assert r.weight_mg == 1 and isinstance(r.weight_mg, int)
    assert parse("J-1042 95.2004 gram").result.needs_clarification      # finer than 1 mg: ask, never round


def test_never_guesses_job_ref():
    r = parse("95.200 gram").result
    assert r.job_ref is None and r.needs_clarification


def test_phone_number_in_text_is_not_a_weight():
    r = parse("my number is 9191000001").result
    assert r.weight_mg is None


def test_readback_formatting():
    assert grams(95200) == "95.200" and grams(-275) == "-0.275" and grams(1) == "0.001"
    assert rupees(952000) == "9,520.00" and rupees(12345678) == "1,23,456.78"
    assert percent_from_bp(330) == "3.30"
    assert spoken_digits(95200, "en-IN") == "nine five point two zero zero"
    with pytest.raises(TypeError):
        grams(95.2)


def evaluate(cases):
    rows = []
    for c in cases:
        r = parse(c["text"]).result
        fields_ok = all(getattr(r, f) == c[f] for f in ("job_ref", "weight_mg", "purity_ppt", "milestone_name")
                        if f in c)
        rows.append({"numeric": "weight_mg" in c or "purity_ppt" in c, "fields_ok": fields_ok,
                     "intent_ok": r.intent.value == c["intent"], "clarify_ok": r.needs_clarification == c["clarify"],
                     "lang_ok": r.language == c["lang"], "text": c["text"]})
    return rows


def test_intake_accuracy_report(capsys):
    rows = evaluate(CASES)
    numeric = [r for r in rows if r["numeric"]]
    acc = lambda key, rs: sum(r[key] for r in rs) / len(rs)   # noqa: E731
    report = (f"Intake set: {len(rows)} sentences ({len(numeric)} with numbers). "
              f"number extraction {acc('fields_ok', numeric):.1%}, intent {acc('intent_ok', rows):.1%}, "
              f"clarification {acc('clarify_ok', rows):.1%}, language {acc('lang_ok', rows):.1%}")
    with capsys.disabled():
        print("\n" + report)
        for r in rows:
            if not all(r[k] for k in ("fields_ok", "intent_ok", "clarify_ok", "lang_ok")):
                print("  MISS:", r["text"])
    assert len(rows) >= 60
    assert acc("fields_ok", numeric) >= 0.95, report
    assert acc("intent_ok", rows) >= 0.95, report
    assert acc("clarify_ok", rows) >= 0.95, report
