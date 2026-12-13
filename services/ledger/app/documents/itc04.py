"""ITC-04 data as CSV (design doc 5.10; plan Task 4).

One file, two kinds of row, mirroring the form's tables:
  table 4   goods sent to a job worker under a challan
  table 5A  goods received back from that job worker, against the original challan
Quantities in grams (UQC "GMS", three decimals) and values in rupees, both formatted from integers.
Rows sorted by challan date, challan number, table, then receipt date, so the same data gives the
same bytes. This prepares the data for the jeweller or his accountant; it is not a filing.
"""
from __future__ import annotations

import csv
import io
from typing import Iterable

from .fmt import grams_plain, rupees_plain
from .models import CHALLAN_RE, Itc04Job

COLUMNS = (
    "table", "job_worker_gstin", "job_worker_state", "job_worker_type", "challan_number", "challan_date",
    "goods_type", "description", "hsn", "uqc", "quantity", "taxable_value_inr",
    "original_challan_number", "original_challan_date", "jw_challan_number", "jw_challan_date",
    "nature_of_job", "losses_uqc", "losses_quantity",
)


def itc04_csv(jobs: Iterable[Itc04Job]) -> str:
    rows: list[tuple[tuple, dict[str, str]]] = []
    for j in jobs:
        if not CHALLAN_RE.match(j.challan_number):
            raise ValueError(f"challan number {j.challan_number!r}: 1 to 16 characters (CGST Rule 55)")
        if sum(r.quantity_mg + r.losses_mg for r in j.returns) > j.quantity_mg:
            raise ValueError(f"{j.challan_number}: more came back (with losses) than was sent")
        worker_type = "Registered" if j.job_worker_gstin else "Unregistered"
        base = {"job_worker_gstin": j.job_worker_gstin or "", "job_worker_state": j.job_worker_state,
                "job_worker_type": worker_type}
        rows.append(((j.challan_date, j.challan_number, "4", ""), {
            **base, "table": "4", "challan_number": j.challan_number, "challan_date": j.challan_date.isoformat(),
            "goods_type": j.goods_type, "description": j.description, "hsn": j.hsn, "uqc": "GMS",
            "quantity": grams_plain(j.quantity_mg), "taxable_value_inr": rupees_plain(j.taxable_value_paise),
        }))
        for r in j.returns:
            rows.append(((j.challan_date, j.challan_number, "5A", r.received_on.isoformat()), {
                **base, "table": "5A", "original_challan_number": j.challan_number,
                "original_challan_date": j.challan_date.isoformat(),
                "jw_challan_number": r.jw_challan_number or "",
                "jw_challan_date": r.jw_challan_date.isoformat() if r.jw_challan_date else "",
                "description": j.description, "hsn": j.hsn, "nature_of_job": r.nature_of_job, "uqc": "GMS",
                "quantity": grams_plain(r.quantity_mg), "losses_uqc": "GMS", "losses_quantity": grams_plain(r.losses_mg),
            }))
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n", restval="")
    w.writeheader()
    for _, row in sorted(rows, key=lambda x: x[0]):
        w.writerow(row)
    return out.getvalue()
