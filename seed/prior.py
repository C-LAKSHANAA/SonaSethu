"""Shop-prior table (seed/shop_prior.json): expected loss range by design type, technique,
weight band and karat. Shared by the seed generator and, later, benchmark_loss (Task 2)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PRIOR_PATH = Path(__file__).with_name("shop_prior.json")

KARAT_BY_PPT = {999: "24K", 995: "24K", 916: "22K", 875: "21K", 833: "20K", 750: "18K", 585: "14K"}


def load_prior(path: Path = PRIOR_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def karat_of(purity_ppt: int) -> str:
    return KARAT_BY_PPT.get(purity_ppt, "*")


def band_of(weight_mg: int, bands: list[dict[str, Any]]) -> str:
    for b in bands:
        if weight_mg >= b["min_mg"] and (b["max_mg"] is None or weight_mg < b["max_mg"]):
            return b["band"]
    raise ValueError(f"no weight band for {weight_mg} mg")


def lookup(prior: dict[str, Any], category: str, technique: str, weight_mg: int, purity_ppt: int) -> dict[str, Any] | None:
    """Most specific matching row: an exact weight band and karat beat '*'."""
    band = band_of(weight_mg, prior["weight_bands"])
    karat = karat_of(purity_ppt)
    best, best_score = None, -1
    for row in prior["rows"]:
        if row["category"] != category or row["technique"] != technique:
            continue
        if row["weight_band"] not in ("*", band) or row["karat"] not in ("*", karat):
            continue
        score = (row["weight_band"] != "*") + (row["karat"] != "*")
        if score > best_score:
            best, best_score = row, score
    return best
