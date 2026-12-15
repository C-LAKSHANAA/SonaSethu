from tests.conftest import LAKSHMI_OWNER, MANJU, OWNER, job


def _manju_id(client, login):
    return client.get("/me", headers=login(MANJU)).json()["party_id"]


def test_jeweller_sees_only_coarse_busy_signal(client, login):
    kid = _manju_id(client, login)
    body = client.get(f"/analytics/capacity/{kid}", headers=login(OWNER)).json()
    assert set(body) == {"karigar_id", "signal"}  # no weeks, no other shops' jobs or names
    full = client.get(f"/analytics/capacity/{kid}", headers=login(MANJU)).json()
    names = {x["jeweller_name"] for w in full["weeks"] for x in w["jobs"]}
    assert {"Sri Lakshmi Gold", "Kaveri Ornaments"} & names


def test_karigar_cannot_read_someone_elses_load(client, login):
    owner_id = client.get("/me", headers=login(OWNER)).json()["party_id"]
    assert client.get(f"/analytics/capacity/{owner_id}", headers=login(MANJU)).status_code == 403


def test_customer_track_page_has_no_gold_or_money(client):
    t = client.get("/public/track/trk_J1042_demo_8f3k2m9q").json()
    s = str(t)
    assert "Manjunath" not in s and "mg" not in s and "paise" not in s and t["huid"] == "AB12CD"


def test_refiner_link_shows_only_the_lot(client):
    lot = client.get("/public/lots/lot_LOT07_demo_k3m9p2v7").json()
    assert "J-1042" not in str(lot) and lot["status"] == "AWAITING_ASSAY"
    done = client.post("/public/lots/lot_LOT07_demo_k3m9p2v7/assay", json={"recovered_fine_mg": 6100, "charges_paise": 150000, "assay_ref": "A-1"}).json()
    assert done["status"] == "ASSAYED"
    assert client.post("/public/lots/lot_LOT07_demo_k3m9p2v7/assay", json={"recovered_fine_mg": 1, "charges_paise": 1}).status_code == 409


def test_work_passport_share_and_verify(client, login):
    K = login(MANJU)
    tok = client.post("/profiles/share", json={"expires_in_days": 7}, headers=K).json()["token"]
    cred = client.get(f"/public/credentials/{tok}").json()
    assert cred["signature_ok"] is True and cred["holder_name"] == "Manjunath K."
    assert client.get("/public/credentials/cred_doesnotexist_123456").status_code == 404


def test_benchmark_explains_itself(client, login):
    O = login(OWNER)
    b = client.get(f"/analytics/benchmark?job_id={job(client, O, 'J-1042')['job_id']}", headers=O).json()
    assert b["band"] == "BORDERLINE" and len(b["comparables"]) == 5 and b["reasons"]


def test_khata_export_pdf(client, login):
    r = client.get("/me/export", headers=login(MANJU))
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_owner_invites_existing_karigar_who_keeps_one_identity(client, login):
    L = login(LAKSHMI_OWNER)
    r = client.post("/team/invite", json={"name": "Abdul", "phone": "9000000007", "role": "karigar"}, headers=L)
    assert r.status_code == 200
    assert any(k["name"] == "Abdul Rahim" for k in client.get("/karigars", headers=L).json())
