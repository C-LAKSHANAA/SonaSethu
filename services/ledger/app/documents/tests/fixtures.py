"""J-1042 and friends, with the golden numbers (plan 3.6) as A's engine returns them."""
from __future__ import annotations

from datetime import date, datetime, timezone

from ..models import (BenchmarkLine, ChallanDoc, CheckWeight, CredentialComponent, CredentialDoc, DisputePackDoc,
                      Image, Itc04Job, Itc04Return, MilestoneLine, OptionLine, Party, Reading, ReceiptDoc, Signature,
                      StatementDoc, VoiceNote)

UTC = timezone.utc


def _pdf_ok() -> bool:
    """WeasyPrint loads only where Pango is installed (Linux, Docker, CI). On Windows it usually is not."""
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:  # ImportError, or OSError when Pango's libraries are missing
        return False


PDF_OK = _pdf_ok()
if not PDF_OK and __import__("os").environ.get("REQUIRE_PDF") == "1":  # CI: a skipped PDF test is a failure
    raise RuntimeError("REQUIRE_PDF=1 but WeasyPrint cannot load (install Pango and fonts)")
NEEDS_PDF = "WeasyPrint cannot load here (it needs Pango); these run in CI and Docker"
RAVI = Party("Ravi Jewellers", gstin="29AAAAA0001A1Z5", address="12 Avenue Road, Bengaluru 560002", state="Karnataka (29)")
MANJU = Party("Manjunath K.", address="4th Cross, Nagarathpete, Bengaluru 560002", state="Karnataka (29)")
ISSUE_ID = "7d1c5a9e-0b6f-4c1e-9a52-1f0e5b7c1042"
SETTLE_ENTRY_ID = "9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b1042"
HASH = "5f2c9a1e7b3d4c6f8a0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a"

RECEIPT = ReceiptDoc(
    entry_id=ISSUE_ID, job_ref="J-1042", entry_type="ISSUE", gross_mg=100000, stone_mg=0, purity_ppt=916, fine_mg=91600,
    scale_id="f60f5143-ad01-41e0-b882-42f9f2214c9a", scale_label="Counter scale (1 mg)", calibration_date=date(2026, 9, 18),
    jeweller=RAVI, karigar=MANJU,
    signatures=(Signature("jeweller", "Ravi Jewellers counter", datetime(2026, 11, 20, 5, 31, tzinfo=UTC)),
                Signature("karigar", "Manjunath K.", datetime(2026, 11, 20, 5, 33, tzinfo=UTC))),
    entry_hash=HASH, created_at=datetime(2026, 11, 20, 5, 30, tzinfo=UTC), demo=True)

STATEMENT = StatementDoc(
    settlement_id="c0ffee00-1042-4000-8000-000000001042", job_ref="J-1042", design="Temple necklace",
    jeweller=RAVI, karigar=MANJU,
    issued_gross_mg=100000, issued_purity_ppt=916, issued_fine_mg=91600,
    piece_gross_mg=95200, piece_purity_ppt=916, piece_fine_mg=87203,
    scrap_gross_mg=1500, scrap_purity_ppt=916, scrap_fine_mg=1374, pending_recoverable_mg=0,
    actual_loss_mg=3023, actual_loss_bp=330, allowed_wastage_bp=300, allowed_wastage_mg=2748, excess_mg=275,
    wastage_margin_mg=-275, labour_weight_mg=95200, labour_rate_paise_per_g=45000, labour_earned_paise=4284000,
    effective_earnings_paise=3919625, gold_rate_paise_per_g=1325000, gold_rate_source="DEMO rate (not market data)",
    gold_rate_timestamp=datetime(2026, 12, 13, 9, 30, tzinfo=UTC), settlement_status="PROPOSED", settlement_option=None,
    options=(OptionLine("KARIGAR_RETURNS_METAL", metal_mg=275), OptionLine("DEDUCT_AT_RATE", amount_paise=364375),
             OptionLine("HOLD_FOR_REFINER"), OptionLine("CARRY_FORWARD", metal_mg=275)),
    signatures=(Signature("jeweller", "Ravi Jewellers counter", None), Signature("karigar", "Manjunath K.", None)),
    verify_entry_id=None,
    benchmark=BenchmarkLine("BORDERLINE", 190, 310, (
        "Loss of 3.30% is above the usual range of 1.90% to 3.10% for handmade necklaces of 60–120 g in 22K.",
        "It is within the upper limit of 3.49%, so it is Borderline, not Needs review.")),
    demo=True)

CHALLAN = ChallanDoc(
    challan_number="RJ/2627/000042", challan_date=date(2026, 11, 20), consigner=RAVI, consignee=MANJU, job_ref="J-1042",
    description="Gold 22K for making one temple necklace", hsn="7108", gross_mg=100000, stone_mg=0, purity_ppt=916,
    fine_mg=91600, value_paise=121370000, return_by=date(2027, 11, 19), verify_entry_id=ISSUE_ID, demo=True)

def _png(width: int = 2, height: int = 2) -> bytes:
    """A small valid grey PNG, built byte for byte so the fixture never changes."""
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x80" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


PNG_SMALL = _png()
DISPUTE = DisputePackDoc(
    dispute_id="d15b07e0-0000-4000-8000-000000001017", job_ref="J-1017", raised_by_side="karigar",
    raised_at=datetime(2026, 12, 6, 9, 0, tzinfo=UTC), jeweller=Party("Kaveri Ornaments"), karigar=Party("Bikash Das"),
    readings=(Reading(datetime(2026, 11, 1, 5, 0, tzinfo=UTC), "ISSUE", "jeweller", 52000, "PHOTO_OCR", "Counter scale (1 mg)"),
              Reading(datetime(2026, 11, 1, 5, 1, tzinfo=UTC), "ISSUE", "karigar", 52000, "VOICE"),
              Reading(datetime(2026, 12, 5, 11, 0, tzinfo=UTC), "RETURN_PIECE", "jeweller", 49800, "TYPED", "Counter scale (1 mg)"),
              Reading(datetime(2026, 12, 5, 11, 2, tzinfo=UTC), "RETURN_PIECE", "karigar", 50050, "VOICE")),
    check_weights=(CheckWeight(datetime(2026, 12, 5, 4, 0, tzinfo=UTC), "Counter scale (1 mg)", 50000, 50001),),
    photos=(Image("Scale display at return", "image/png", PNG_SMALL, datetime(2026, 12, 5, 11, 0, tzinfo=UTC)),),
    milestones=(MilestoneLine("casting", date(2026, 11, 8), date(2026, 11, 9), "DONE"),
                MilestoneLine("polishing", date(2026, 12, 1), date(2026, 12, 4), "DONE")),
    voice_notes=(VoiceNote(datetime(2026, 12, 5, 11, 3, tzinfo=UTC), "karigar", "bn-IN", "Mera kaanta 50 gram 50 dikha raha hai."),),
    verify_entry_id="aa11bb22-0000-4000-8000-000000001017", demo=True)

CREDENTIAL = CredentialDoc(
    holder_name="Manjunath K.", role="karigar", issued_at=datetime(2026, 12, 13, 10, 0, tzinfo=UTC),
    expires_at=datetime(2027, 1, 12, 10, 0, tzinfo=UTC),
    components=(CredentialComponent("jobs_completed", "38 jobs", ("38 jobs signed by both sides: 14 necklaces, 13 chains, 11 bangles.",)),
                CredentialComponent("on_time_rate", "92%", ("35 of 38 delivered by the agreed due date.",))),
    url="http://localhost:3000/credential/AAAAAAAAAAAAAAAAAAAAAAtesttokenAAAAAAAAAAAAA", demo=True)

ITC04 = (
    Itc04Job("RJ/2627/000042", date(2026, 11, 20), None, "Karnataka (29)", "Gold 22K for making one temple necklace", "7108",
             100000, 121370000, returns=(Itc04Return(date(2026, 12, 4), None, None, "Making of gold jewellery", 96700, 3300),)),
    Itc04Job("RJ/2627/000007", date(2026, 10, 2), "29BBBBB0002B1Z6", "Karnataka (29)", "Gold 22K for making two bangles", "7108",
             40000, 48550000),
)
