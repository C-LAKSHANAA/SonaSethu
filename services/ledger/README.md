# SonaSetu ledger service

The API behind the web app: phone-OTP login, blind dual capture (Do-Kaanta), dual signatures,
a per-shop hash chain, settlements computed by `packages/finegold`, the karigar's account
(Mera Khata), the fair-loss benchmark (Panch), capacity and risk (Muhurat), the work passport
(Sona Patra), and public pages for customers, refiners and verification.

## Run it

```bash
pip install -r requirements.txt            # from the repo root
cd services/ledger
DEMO_LOGIN_CODE=123456 python main.py       # http://localhost:8000/docs
```

An empty database is seeded with a demo shop (`SEED_DEMO=true`): Ravi Jewellers, karigars
Manjunath K. and Abdul Rahim, two more shops Manjunath works for, five signed past jobs, and
J-1042/J-1043/J-1044 at different stages. All of it is created through the same ledger rules
real users go through. Demo logins (code `123456`, only these seeded numbers):

| Number | Who |
|---|---|
| 9000000001 | Ravi Jewellers, owner |
| 9000000002 | Ravi Jewellers, counter staff |
| 9000000003 | Manjunath K., karigar (works for 3 shops) |
| 9000000004 | Manjunath's helper (records readings, cannot sign) |
| 9000000006 | Ravi's agent (reads and drafts, can never sign or pay) |
| 9000000007 | Abdul Rahim, karigar |
| 9000000011 | Sri Lakshmi Gold, owner |

Then run the web app with `NEXT_PUBLIC_API_BASE=http://localhost:8000` and log in as the shop in
one browser and the karigar in another (or a private window).

## Rules the code enforces (each has a test in `tests/`)

- Who signs is taken from the login token, never from the request body.
- A reading never reaches the other side before both are in; readings are tagged with who sent them.
- Readings match within 2 x the scale's resolution, and purity and stone count must agree.
  A mismatch is kept in history and starts a new round; the latest readings decide.
- The shop starts every weighing; the karigar (or his helper) adds his own reading; only the karigar signs.
- Locked entries and signatures can never be updated or deleted (ORM guard); each locked entry is
  SHA-256 chained per shop and can be checked at `GET /entries/{id}/verify`.
- A settlement is final only when both sides sign the same option; agents can draft but get 403 on
  signing, capturing and payments.
- A jeweller sees only a karigar's coarse busy level, never his other shops' jobs.
- OTPs are random, hashed, expire in 10 minutes, burn after 5 wrong tries, max 5 per hour.
- Production refuses to start without a strong `JWT_SECRET` and explicit `CORS_ORIGINS`.

## Configuration

See `.env.example`. Production: `APP_ENV=production`, PostgreSQL `DATABASE_URL`, a random
`JWT_SECRET`, `CORS_ORIGINS=https://your-web-domain`, and `SMS_PROVIDER=msg91` (or `twilio`).

## Tests

```bash
pytest services/ledger/tests packages/finegold/tests    # from the repo root
```

## Not done yet

- Alembic migrations (tables are created on start-up; fine for a fresh database).
- WhatsApp/voice agents are in `services/agents` and are not yet wired to this API.
- Dust-lot allocation back to jobs as dual-signed credit entries (the refiner's assay is recorded).
- GST delivery challan and ITC-04 export.
- Evidence files are stored in the database; move them to object storage for real volumes.
- `contracts/openapi.yaml` predates this service; `/docs` on the running service is the current API.
