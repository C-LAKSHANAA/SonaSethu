"""Ledger tool wrappers, the per-agent allowlist and the agent-token boundary."""
import httpx
import pytest

from app.identity.directory import IdentityDirectory
from app.tools import wrappers
from app.tools.client import LedgerClient, LedgerError
from app.tools.gateway import AGENT_TOOLS, ToolGateway, ToolNotAllowed
from app.tools.mock_ledger import MOCK_AGENT_TOKEN, create_mock_ledger
from app.tools.wrappers import TOOLS, ToolContext

K1 = "00000000-0000-4000-8000-000000000101"
K2 = "00000000-0000-4000-8000-000000000102"
HELPER = "00000000-0000-4000-8000-000000000201"
J1 = "00000000-0000-4000-8000-000000000001"
J1042_ID = "10420000-0000-4000-8000-000000001042"


def mock_client(token=MOCK_AGENT_TOKEN):
    app = create_mock_ledger(MOCK_AGENT_TOKEN, IdentityDirectory.from_file(None))
    return LedgerClient("http://mock-ledger", token, transport=httpx.ASGITransport(app=app)), app


def fake_client(handler):
    return LedgerClient("http://ledger.test", "tok", transport=httpx.MockTransport(handler))


def test_no_protected_tool_exists():
    wrappers.assert_no_protected_tools()
    banned = ("attest", "lock", "confirm", "sign", "release", "approve", "upi", "payment", "capture", "assay")
    for name, spec in TOOLS.items():
        assert not any(b in name or b in spec.path for b in banned), name
        assert spec.kind in ("read", "draft", "remind")


@pytest.mark.anyio
@pytest.mark.parametrize("path", ["/attestations", "/captures", "/settlements/s1/attest", "/milestones/m1/confirm",
                                  "/payments/upi-request", "/payments/p1/confirm", "/lots/l1/assay", "/jobs",
                                  "/entries", "/disputes", "/settlements/draft", "/jobs/draft"])
async def test_agent_token_cannot_perform_protected_operations(path):
    client, app = mock_client()
    with pytest.raises(LedgerError) as err:
        await client.request("POST", path, on_behalf_of=K1, json={})
    assert err.value.code == "FORBIDDEN_ROLE" and err.value.status == 403


@pytest.mark.anyio
async def test_wrong_token_is_unauthorized():
    client, _ = mock_client(token="stolen")
    gw = ToolGateway(client)
    res = await gw.call(ToolContext(K1, "karigar", "saathi"), "read_my_account")
    assert not res.ok and res.error_code == "UNAUTHORIZED"


@pytest.mark.anyio
async def test_read_success_and_scoping():
    client, _ = mock_client()
    gw = ToolGateway(client)
    acc = await gw.call(ToolContext(K1, "karigar", "saathi"), "read_my_account")
    assert acc.ok and len(acc.data.balances_by_jeweller) == 3
    assert all(isinstance(b.metal_balance_mg, int) for b in acc.data.balances_by_jeweller)
    k2_jobs = await gw.call(ToolContext(K2, "karigar", "saathi"), "list_jobs")
    assert [j.job_ref for j in k2_jobs.data] == ["J-1050"]          # Rakesh never sees Manjunath's jobs
    other = await gw.call(ToolContext(K2, "karigar", "saathi"), "find_job_by_ref", {"job_ref": "J-1043"})
    assert other.ok and other.data is None


def test_allowlists():
    gw = ToolGateway(client=None)
    assert AGENT_TOOLS["intake"] == frozenset() and AGENT_TOOLS["manager"] == frozenset()
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("munim", "read_my_account", "jeweller_owner")     # not in munim's list
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("saathi", "list_jobs", "jeweller_owner")          # saathi serves karigars only
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("munim", "list_jobs", "karigar")
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("panch", "draft_entry", "karigar")
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("saathi", "send_reminder", "karigar_helper")      # helper cannot speak for karigar
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("saathi", "attest_settlement", "karigar")         # unknown tool
    gw.check_allowed("saathi", "draft_entry", "karigar_helper")


@pytest.mark.anyio
async def test_input_validation_blocks_floats():
    client, app = mock_client()
    gw = ToolGateway(client)
    res = await gw.call(ToolContext(K1, "karigar", "saathi", "k1"), "draft_entry",
                        {"job_id": J1042_ID, "entry_type": "RETURN_PIECE", "value_mg": 95.2,
                         "purity_ppt": 916, "source": "TYPED", "confirmed_by_party_id": K1})
    assert not res.ok and res.error_code == "VALIDATION_ERROR" and app.state.drafts == []


@pytest.mark.anyio
async def test_draft_is_idempotent():
    client, app = mock_client()
    gw = ToolGateway(client)
    args = {"job_id": J1042_ID, "entry_type": "RETURN_PIECE", "value_mg": 95200, "purity_ppt": 916,
            "source": "VOICE", "confirmed_by_party_id": K1}
    a = await gw.call(ToolContext(K1, "karigar", "saathi", "same-key"), "draft_entry", args)
    b = await gw.call(ToolContext(K1, "karigar", "saathi", "same-key"), "draft_entry", args)
    assert a.ok and b.ok and len(app.state.drafts) == 1


@pytest.mark.anyio
async def test_timeout_maps_to_ledger_timeout():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)
    res = await ToolGateway(fake_client(handler)).call(ToolContext(K1, "karigar", "saathi"), "read_my_account")
    assert not res.ok and res.error_code == "LEDGER_TIMEOUT"


@pytest.mark.anyio
async def test_float_from_ledger_is_rejected_as_bad_response():
    def handler(request):
        return httpx.Response(200, json={"party_id": K1, "balances_by_jeweller": [
            {"jeweller_id": J1, "metal_balance_mg": 95.2, "money_balance_paise": 0}]})
    res = await ToolGateway(fake_client(handler)).call(ToolContext(K1, "karigar", "saathi"), "read_my_account")
    assert not res.ok and res.error_code == "BAD_RESPONSE"


@pytest.mark.anyio
async def test_error_envelope_is_parsed():
    def handler(request):
        return httpx.Response(404, json={"error": {"code": "NOT_FOUND", "message": "no job", "details": {}}})
    res = await ToolGateway(fake_client(handler)).call(ToolContext(K1, "karigar", "saathi"), "read_job",
                                                       {"job_id": J1042_ID})
    assert res.error_code == "NOT_FOUND"


@pytest.mark.anyio
async def test_capacity_hides_details_from_jewellers():
    client, _ = mock_client()
    gw = ToolGateway(client)
    jeweller_view = await gw.call(ToolContext(J1, "jeweller_owner", "munim"), "capacity_check", {"karigar_id": K1})
    assert jeweller_view.data.level == "FULL" and jeweller_view.data.utilisation_pct is None
    own = await gw.call(ToolContext(K1, "karigar", "saathi"), "capacity_check", {"karigar_id": K1})
    assert own.data.utilisation_pct == 130


@pytest.mark.anyio
async def test_writes_are_not_retried():
    calls = []

    def handler(request):
        calls.append(request.method)
        return httpx.Response(503)
    gw = ToolGateway(fake_client(handler))
    res = await gw.call(ToolContext(K1, "karigar", "saathi", "k"), "draft_milestone",
                        {"job_id": J1042_ID, "milestone_name": "casting", "actual_date": "2026-12-13"})
    assert not res.ok and calls == ["POST"]


def test_no_tool_can_settle_or_create_a_job():
    """create_job and settle are forbidden to agents: no tool, alias or allowlist entry reaches them."""
    assert wrappers.FORBIDDEN_OPERATIONS == ("attest", "lock", "confirm_payment", "settle", "create_job")
    for name, spec in TOOLS.items():
        if spec.method != "GET":
            assert spec.path not in ("/settlements/draft", "/jobs", "/jobs/draft"), name
        assert name not in ("compute_settlement_draft", "create_job_draft", "settle", "create_job"), name
    for agent, tools in AGENT_TOOLS.items():
        assert not tools - set(TOOLS), agent        # every allowlisted tool is a real, checked tool


@pytest.mark.anyio
async def test_hisaab_reads_settlement_without_drafting():
    client, app = mock_client()
    gw = ToolGateway(client)
    ctx = ToolContext(K1, "karigar", "hisaab")
    summary = await gw.call(ctx, "analysis_summary", {"job_id": J1042_ID})
    assert summary.ok and summary.data.excess_mg == 275 and summary.data.band == "BORDERLINE"
    rows = await gw.call(ctx, "read_settlements", {"job_id": J1042_ID})
    assert rows.ok and rows.data[0].gold_rate_paise_per_g == 1300000
    assert app.state.drafts == []                    # reading never creates anything
    with pytest.raises(ToolNotAllowed):
        gw.check_allowed("panch", "analysis_summary", "karigar")
