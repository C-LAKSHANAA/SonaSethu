"""The shop prior: the expected-loss table both sides sign at onboarding (design doc 5.7).

Same format as seed/shop_prior.json. The caller loads it and passes it in; analytics never reads
files or the database."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

KARAT_BY_PPT = {999: "24K", 995: "24K", 916: "22K", 875: "21K", 833: "20K", 750: "18K", 585: "14K"}


@dataclass(frozen=True)
class PriorRow:
    category: str
    technique: str
    weight_band: str  # "60-120g" or "*"
    karat: str  # "22K" or "*"
    mean_bp: int
    sd_bp: int
    source: str = ""


@dataclass(frozen=True)
class WeightBand:
    band: str
    min_mg: int
    max_mg: int | None


@dataclass(frozen=True)
class PriorTable:
    rows: tuple[PriorRow, ...]
    weight_bands: tuple[WeightBand, ...]
    status: str = ""

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "PriorTable":
        rows = tuple(PriorRow(r["category"], r["technique"], r["weight_band"], r["karat"], int(r["mean_bp"]),
                              int(r["sd_bp"]), r.get("source", "")) for r in d["rows"])
        for r in rows:
            if type(r.mean_bp) is not int or type(r.sd_bp) is not int or r.sd_bp <= 0:
                raise ValueError(f"bad prior row {r}")
        bands = tuple(WeightBand(b["band"], b["min_mg"], b["max_mg"]) for b in d["weight_bands"])
        return cls(rows, bands, d.get("status", ""))

    def band_of(self, weight_mg: int) -> str:
        for b in self.weight_bands:
            if weight_mg >= b.min_mg and (b.max_mg is None or weight_mg < b.max_mg):
                return b.band
        raise ValueError(f"no weight band for {weight_mg} mg")

    def lookup(self, category: str, technique: str, weight_mg: int, purity_ppt: int) -> PriorRow | None:
        """Most specific matching row: an exact weight band and karat beat '*'."""
        band = self.band_of(weight_mg)
        karat = KARAT_BY_PPT.get(purity_ppt, "*")
        best, best_score = None, -1
        for row in self.rows:
            if row.category != category or row.technique != technique:
                continue
            if row.weight_band not in ("*", band) or row.karat not in ("*", karat):
                continue
            score = (row.weight_band != "*") + (row.karat != "*")
            if score > best_score:
                best, best_score = row, score
        return best
