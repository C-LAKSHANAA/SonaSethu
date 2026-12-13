"""Analytics responses use the field names in contracts/openapi.yaml (read as data).
Fields beyond it are only the ones requested from A in docs/contract-requests/D-001.md (G22, G23)."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from .. import JobPlan, ProfileEvent, Step, capacity_signal, forecast_risk, trust_profile
from .test_analytics_benchmark import j1042

yaml = pytest.importorskip("yaml")
OPENAPI = Path(__file__).resolve().parents[5] / "contracts" / "openapi.yaml"
pytestmark = pytest.mark.skipif(not OPENAPI.exists(), reason="contracts/openapi.yaml not present")
REQUESTED = {"/analytics/risk": {"level"}, "/analytics/benchmark": set()}


def response_schema(path: str) -> dict:
    spec = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))

    def deref(s):
        while isinstance(s, dict) and "$ref" in s:
            node = spec
            for part in s["$ref"].lstrip("#/").split("/"):
                node = node[part]
            s = node
        return s
    s = deref(spec["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]["schema"])
    return {k: deref(v) for k, v in s["properties"].items()}


def test_benchmark():
    props = response_schema("/analytics/benchmark")
    d = j1042().to_dict("631c2df0-b3da-4524-856a-8b03be4f5405")
    assert set(d) == set(props)
    assert props["band"]["enum"] == ["NORMAL", "BORDERLINE", "NEEDS_REVIEW"]


def test_benchmark_comparable_items():
    from .test_analytics_benchmark import hist
    item_props = set(response_schema("/analytics/benchmark")["comparables"]["items"]["properties"])
    d = j1042([hist(1, 300)]).to_dict("x")
    assert set(d["comparables"][0]) == item_props | {"weight_mg"}  # weight_mg: G23


def test_risk():
    props = set(response_schema("/analytics/risk"))
    r = forecast_risk(JobPlan("J", "necklace", "handmade", date(2026, 12, 30), (Step("setting", 3),)), [], 1.0,
                      date(2026, 12, 14), seed=1)
    assert set(r.to_dict()) == props | REQUESTED["/analytics/risk"]


def test_capacity():
    props = response_schema("/analytics/capacity/{karigar_id}")
    assert set(capacity_signal(30, 48).to_dict()) == set(props)
    assert props["level"]["enum"] == ["AVAILABLE", "BUSY", "FULL"]


def test_profile():
    props = set(response_schema("/profiles/{party_id}"))
    assert set(trust_profile("karigar", [ProfileEvent("PAYMENT", "j", True, {"method": "UPI", "days_to_payment": 1})])
               .to_dict("p")) == props
