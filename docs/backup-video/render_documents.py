"""Render page 1 of the J-1042 statement and the challan (D's real renderers) for the backup video.
Run from the repo root: python docs/backup-video/render_documents.py"""
import os
import subprocess
import sys
from pathlib import Path

work = Path(os.environ.get("VIDEO_WORK", "/tmp/sonasetu-video"))
(work / "shots").mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path("services/ledger/app").resolve()))
from documents import render_challan_pdf, render_statement_pdf  # noqa: E402
from documents.tests import fixtures as F  # noqa: E402

for name, pdf in (("30_statement", render_statement_pdf(F.STATEMENT)), ("31_challan", render_challan_pdf(F.CHALLAN))):
    (work / f"{name}.pdf").write_bytes(pdf)
    subprocess.run(["pdftoppm", "-r", "130", "-jpeg", "-jpegopt", "quality=92", "-f", "1", "-l", "1",
                    str(work / f"{name}.pdf"), str(work / "shots" / name)], check=True)
print("rendered statement and challan pages into", work / "shots")
