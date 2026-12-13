# infra/ (owner: D)

Local stack, CI and deployment for SonaSetu. `infra/anchor/` belongs to A.

## Start everything with one command

You need Docker Desktop (Windows/macOS) or Docker Engine (Linux). From the repo root:

```powershell
.\infra\up.ps1              # Windows
```
```bash
sh infra/up.sh              # macOS / Linux
```

The first run creates `infra/.env` with random local secrets. Never commit that file (it is in `.gitignore`).
It then builds the images, starts the services and waits until they answer:

| | URL | Owner |
|---|---|---|
| web | http://localhost:3000 | C |
| ledger | http://localhost:8000/docs | A, with D's analytics and documents |
| agents | http://localhost:8100/status (simulator on) | B |
| postgres | `localhost:5432`, user `sonasetu`, password in `infra/.env` | schema from `contracts/`, demo data from `seed/` |

| Option (PowerShell / sh) | Effect |
|---|---|
| `-Fixtures` / `--fixtures` | Web uses C's built-in demo data: the whole J-1042 demo works without the backend. Log in as `+919000000001`. |
| `-Mock` / `--mock` | Web calls a Prism mock of `contracts/openapi.yaml` on http://localhost:4010 |
| `-Fresh` / `--fresh` | Deletes the database volume first, so the schema and demo data reload |
| `-Down` / `--down` | Stops everything |

By default the web calls the real ledger, so screens work as A's endpoints are implemented.

### Database start-up

On the first start of a new volume, Postgres runs `infra/db/`:

1. `10-schema.sh` loads `contracts/schema.sql`. With `SCHEMA_STRICT=1` (CI) any error stops it. With
   `SCHEMA_STRICT=0` (local default) it loads what it can and prints every error. Today the schema has known
   errors: see `docs/contract-requests/D-004.md`.
2. `20-seed.sh` loads `seed/out/seed.sql` (parties, relationships, scales), all or nothing. `SEED=0` skips it.

These scripts run only for a new volume. After a schema change, use `-Fresh`.

## CI (`.github/workflows/ci.yml`)

Runs on every push and on pull requests to `main`:

| Job | Checks |
|---|---|
| Secret scan | gitleaks over the whole git history |
| Python lint | ruff, errors only (syntax, undefined names), repo-wide |
| Ledger … (Python) | finegold, golden J-1042, ledger tests, then D's seed, analytics and documents tests. Pango is installed, and `REQUIRE_PDF=1` turns a skipped PDF test into a failure |
| Agents (Python) | B's tests, with B's own requirements |
| Schema loads in Postgres | strict load of `schema.sql`, then the seed, then append-only is checked (continue-on-error until D-004) |
| Web | typecheck, lint, vitest, build, Playwright smoke (J-1042 settlement and Do-Kaanta) |
| OpenAPI lint | Spectral, errors only |
| Compose | env examples in sync (`infra/scripts/check_env.py`), images build, the stack starts and answers |

Other workflows:
- `e2e.yml` runs the end-to-end scenarios on every pull request to `main` and nightly (see `tests/e2e/README.md`).
- `validate-workflows.yml` runs actionlint and yamllint on workflow changes.
- `db.yml` sets up the Supabase database (manual).
- `anchor.yml` is the daily hash anchor (A's script).
- `cd.yml` checks the deployed services after CI passes on `main`.

## Files

| File | What |
|---|---|
| `docker-compose.yml` | the stack; ports bind to 127.0.0.1 only |
| `Dockerfile.ledger`, `Dockerfile.agents`, `Dockerfile.web` | images. Built from the repo root; they listen on `$PORT` (Render) |
| `requirements-ledger.txt` | ledger runtime packages (A's pins, plus WeasyPrint and qrcode for D's documents) |
| `db/` | Postgres first-start scripts |
| `env/` | per-mode overrides used by the up scripts |
| `.env.example` | every local setting; the up scripts copy it to `.env` |
| `render.yaml` | Render Blueprint for ledger and agents |
| `DEPLOY.md` | Vercel, Render and Supabase setup |
| `scripts/check_env.py` | fails CI if the code reads an env var that no `.env.example` lists |
