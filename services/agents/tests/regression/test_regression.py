"""Run every YAML regression case (tests/regression/cases) through the API with local mocks."""
import pytest
from fastapi.testclient import TestClient

from tests.regression.runner import load_cases, run_case

CASES = load_cases()


def test_case_count():
    assert len(CASES) >= 30
    langs = {c["id"].split("-")[0] for c in CASES}
    assert langs == {"en", "hi", "kn"}


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case(case):
    from app.main import app
    with TestClient(app) as client:          # fresh services: no state leaks between cases
        failures = run_case(client, case)
    assert not failures, f"{case['id']} ({case['description']}):\n  " + "\n  ".join(failures)
