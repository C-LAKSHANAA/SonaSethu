# Contract change proposals from Person B (agents and channels)

**Status:** proposals for Person A and the team. Nothing here has been changed in `contracts/`.
**Based on:** `contracts/openapi.yaml` on branch `origin/feat/contract-day` (commit 4414899), which
is not yet merged to `main`.
**Code impact:** every endpoint below that is not yet in the contract is wrapped in
`services/agents/app/tools/wrappers.py` with `verified=False`. Against the real ledger those
calls fail cleanly (NOT_FOUND, so the user is told the ledger is unavailable). The in-process
mock ledger implements them so the demo works end to end.

Each proposal says what is needed, why, and the smallest change that would do.

---

## P-0 Which endpoints accept the agent token? (blocking)

Only `POST /agent-runs` declares `security: [AgentBearer]`. Every read the agents rely on
(`GET /jobs`, `/jobs/{id}`, `/me/account`, `/entries/{id}`, `/analytics/*`,
`/disputes/{id}/pack`, `POST /settlements/draft`, `POST /milestones/draft`) lists only the
user `Bearer` scheme.

**Proposal:** add `- AgentBearer: []` as an alternative security entry on those operations, and
document the rule from the plan: the agent role may GET, call `*/draft` and `*/remind`, and post
`/agent-runs`; everything else returns `403 FORBIDDEN_ROLE`.

## P-1 Agent draft endpoints that are missing

| Needed by | Proposed endpoint | Why |
|---|---|---|
| Saathi / Munim (weight read-back confirmed on WhatsApp) | `POST /entries/draft` body `{job_id, entry_type: ISSUE\|RETURN_PIECE\|RETURN_SCRAP, value_mg:int, purity_ppt:int?, source: VOICE\|TYPED\|PHOTO_OCR, confirmed_by_party_id}` returns `{id, status:"DRAFT"}` | `POST /captures` is human-only (blind dual capture). The agent needs a *draft* the human then captures or attests in the app. |
| Munim (jeweller dictates a new job) | `POST /jobs/draft` with the same body as `POST /jobs`, returns a DRAFT job | `POST /jobs` is not open to the agent role. |
| Muhurat / Saathi reminders | `POST /jobs/{id}/remind` body `{reminder_type: PENDING_READING\|PENDING_SIGNATURE\|PAYMENT_DUE\|DEADLINE_RISK\|MILESTONE, to_party_id?}` | The plan says agents may "remind", but no remind endpoint exists. |

All three should honour an `Idempotency-Key` header. The agents send `confirm-<token>`, so a
retried webhook never creates two drafts.

## P-2 Acting on behalf of a person: `X-On-Behalf-Of`

One agent token serves every user, so the ledger cannot tell *whose* data to return from
`GET /me/account` or `GET /jobs`.

**Proposal:** the agent sends `X-On-Behalf-Of: <party_id>` (resolved by the agents service from the
verified WhatsApp sender, never from message text). The ledger scopes results exactly as if that
party had called with their own token, and rejects ids it does not know. The agents service
already sends this header on every call.

## P-3 Audit fields on `/agent-runs`, and conversations

`POST /agent-runs` takes `{agent_name, input_hash, tools_called, output}`. The agents also need to
record **who approved** (the party that pressed Yes), a **status** (OK / REFUSED / CLARIFY /
DRAFTED / ERROR) and the time. These are currently put inside `output`.

**Proposal:** optional top-level `approver_party_id`, `status` and `created_at`. Optionally,
`POST /conversations` to match the `conversations` table already in `schema.sql`.

## P-4 Human job reference (`job_ref`)

People say "J-1042". The `Job` schema has only a UUID `id`.

**Proposal:** add `job_ref: string` (pattern `^J-\d{3,6}$`) to `Job`, plus `GET /jobs?job_ref=J-1042`.
The agents currently list the caller's jobs and match `job_ref` locally.

## P-5 Names and signs in `/me/account`

`balances_by_jeweller[]` has `jeweller_id` but no name, so the bot cannot say "with Ravi
Jewellers" without a second lookup. The sign convention of `metal_balance_mg` and
`money_balance_paise` (who owes whom) is also not documented.

**Proposal:** add `jeweller_name` and document the signs. The bot currently shows the gold
balance with its raw sign and makes no claim about direction. The "money due" reply assumes
that a positive `money_balance_paise` means the jeweller owes the karigar. Please confirm or
correct this. A short note in the schema description is enough.

## P-6 Phone number to party lookup

WhatsApp gives a phone number; the ledger works in party UUIDs. Today the agents service uses a
local file of fictional demo parties (`app/identity/demo_parties.json`).

**Proposal:** `GET /parties/by-contact?channel=whatsapp&id=91XXXXXXXXXX` (agent token only) returns
`{party_id, role, name, language, karigar_id?}`.

## P-7 Conflicts to settle as a team

1. **Relayed confirmations.** The plan lists `/milestones/{id}/confirm` and `/attestations` as
   "B relays human confirmation", but the contract forbids the agent role on both. The agents
   service follows the contract: it only creates drafts, and the human confirms in the app.
   If WhatsApp confirmation should count, the ledger needs a signed or one-time-code relay
   design. It should not simply allow the agent token.
2. **UPI requests.** Hisaab's description mentions creating a UPI request, but
   `POST /payments/upi-request` is not agent-callable. Hisaab only explains, for now.
3. **Disputes.** `POST /disputes` is not agent-callable, so Panch explains how to raise a
   dispute in the app and shares the benchmark. It does not open the dispute itself.
4. **Design doc section 6.2** (tools per agent) is referenced but missing from the PDF given to
   Person B. The allowlist in `app/tools/gateway.py` is my reading of the plan. A proposed
   `contracts/tool-map.md` is below.
5. **Python version.** The plan says 3.11; the only interpreter on this machine was 3.13.0, and
   all agents code and tests were run on 3.13.
6. **Repository README on `main`** describes an older layout. It was left unchanged (not B's file).

## Proposed `contracts/tool-map.md`

| Tool | Endpoint | Kind | In contract? | Agents |
|---|---|---|---|---|
| read_job | GET /jobs/{id} | read | yes | saathi, munim, muhurat, hisaab, panch |
| list_jobs | GET /jobs | read | yes | saathi, munim, muhurat |
| find_job_by_ref | GET /jobs (+P-4) | read | partly | saathi, munim, muhurat, hisaab, panch |
| read_my_account | GET /me/account | read | yes | saathi |
| read_draft | GET /entries/{id} | read | yes | saathi, munim, hisaab, panch |
| capacity_check | GET /analytics/capacity/{karigar_id} | read | yes | saathi, munim, muhurat |
| get_risk | GET /analytics/risk?job_id | read | yes | saathi, munim, muhurat |
| get_benchmark | GET /analytics/benchmark?job_id | read | yes | saathi, hisaab, panch |
| build_evidence_pack | GET /disputes/{id}/pack | read | yes | saathi, panch |
| compute_settlement_draft | POST /settlements/draft | draft | yes | munim, hisaab |
| draft_milestone | POST /milestones/draft | draft | yes | saathi, muhurat |
| draft_entry | POST /entries/draft | draft | **P-1** | saathi, munim |
| create_job_draft | POST /jobs/draft | draft | **P-1** | munim |
| send_reminder | POST /jobs/{id}/remind | remind | **P-1** | saathi (not helpers), munim, muhurat |

Intake and Manager call no tools. No tool exists for attest, lock, sign, confirm payment,
release money, captures or assay. `assert_no_protected_tools()` enforces this when the service
starts.
