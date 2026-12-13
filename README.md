# SonaSetu: Gold Bridge

A shared gold job-work ledger for jewellers and karigars (artisan goldsmiths), built with agentic AI.

[![CI/CD Status](https://github.com/C-LAKSHANAA/SonaSetu/actions/workflows/ci.yml/badge.svg)](https://github.com/C-LAKSHANAA/SonaSetu/actions/workflows/ci.yml)
[![CD Status](https://github.com/C-LAKSHANAA/SonaSetu/actions/workflows/cd.yml/badge.svg)](https://github.com/C-LAKSHANAA/SonaSetu/actions/workflows/cd.yml)

## Quick Start

### Local Development

1. **Clone and set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

2. **Start the mock API server:**
   ```bash
   make mock
   ```
   The API will be available at `http://localhost:4010` with the OpenAPI spec from `contracts/openapi.yaml`.

3. **Start the full stack (requires Docker):**
   ```bash
   make docker-up
   ```

## Project Structure

```
sonasetu/
├── contracts/              # API spec, schema, tool map (all 4 people review changes)
│   ├── openapi.yaml
│   ├── schema.sql
│   └── tool-map.md
├── apps/
│   └── web/               # Next.js PWA (C)
├── services/
│   ├── ledger/            # FastAPI ledger service (A, D owns analytics/documents)
│   │   └── app/
│   │       ├── repositories/interfaces.py  # D's data interface (A)
│   │       ├── analytics/  # Analytics functions (D)
│   │       ├── documents/  # PDF/CSV generators (D)
│   │       └── routers/analytics.py, documents.py  (D)
│   └── agents/            # AI agents, channels (B)
├── packages/
│   ├── finegold/          # Integer gold math (A)
│   └── prompts/           # Agent instructions (B writes code, D writes content)
├── seed/                  # Demo data generator (D)
├── infra/                 # Docker, CI, deploy config (D, except anchor is A)
│   ├── docker-compose.yml
│   └── anchor/            # Daily hash anchor job (A)
├── tests/e2e/             # Playwright tests (D)
└── docs/                  # Design doc, demo script (D)
```

## Key Concepts

### Do-Kaanta (Blind Dual Capture)
Both jeweller and karigar record gold weight independently. The system compares readings and locks the entry only if they match within scale tolerance.

### Fine Gold Accounting
All balances in integer milligrams of pure gold. Purity changes cannot hide as "wastage".

### Agents Draft, People Sign
AI agents (Saathi, Munim, Panch, Muhurat, Hisaab) draft entries, explain numbers, and chase approvals. Only humans can lock entries, sign settlements, or release money.

### Silence Is Never Consent
Nothing auto-approves. Every action requires explicit human attestation.

## Development Rules

**Units (from section 3.1 of Implementation Plan):**
- Weights: integer milligrams, fields end in `_mg`
- Purity: integer parts per thousand, fields end in `_ppt` (916 = 22K)
- Percentages: integer basis points, fields end in `_bp` (300 = 3.00%)
- Money: integer paise, fields end in `_paise`
- Fine gold: `fine_mg = round_half_even(gross_mg × purity_ppt ÷ 1000)`, computed in `packages/finegold` only

**Golden Test (J-1042):**
Every layer must reproduce these numbers:
- Issued: 100,000 mg at 916 ppt → 91,600 mg fine
- Piece returned: 95,200 mg at 916 ppt → 87,203 mg fine
- Scrap: 1,500 mg at 916 ppt → 1,374 mg fine
- Allowed wastage: 300 bp (3.00%) = 2,748 mg fine
- Actual loss: 3,023 mg (330 bp)
- Excess: 275 mg
- Band: BORDERLINE

**Git Workflow:**
- Main is always deployable, protected from direct pushes
- Work on branches: `feat/<area>-<what>`, `fix/<area>-<what>`
- Commits: small, with `feat:`, `fix:`, `test:`, `docs:` or `chore:` prefix
- PRs: ~400 lines max, one purpose each, one review minimum
- Contracts change: needs all four approvals, labelled `contract`
- One file, one owner: request PRs to edit another's directory

## Testing

```bash
# Python tests (ledger, analytics, documents)
make test

# TypeScript/frontend
make test-web

# End-to-end (Playwright + WhatsApp simulator)
make test-e2e

# Mock server for integration testing
make mock
```

## CI/CD

The project has automated CI/CD pipelines:

- **CI Pipeline** (`.github/workflows/ci.yml`):
  - Runs on every push and PR
  - Security scanning, unit tests, type checking, contract validation
  - See [CI/CD Guide](.github/CI_CD_GUIDE.md) for details

- **CD Pipeline** (`.github/workflows/cd.yml`):
  - Deploys to staging on main branch push
  - Deploys to production on version tags (e.g., `git tag v1.0.0`)
  - Includes monitoring and health checks

**Important:** Every commit must pass the golden test (J-1042) for settlement calculations.

```bash
# Run locally before pushing
pytest packages/finegold/tests/test_core.py::TestValidateSettlement::test_j1042_golden_test -v
```

For full CI/CD documentation, see [CI/CD Guide](.github/CI_CD_GUIDE.md).

## API Documentation

The OpenAPI spec is at `contracts/openapi.yaml`. View it with:
```bash
npx swagger-ui-express serve contracts/openapi.yaml
```

Or use the mock server:
```bash
make mock
# Navigate to http://localhost:4010
```

## Contacts

- **Person A** (Ledger & Integrity): @person-a
- **Person B** (Agents & Channels): @person-b
- **Person C** (Frontend & Experience): @person-c
- **Person D** (Intelligence & Delivery): @person-d

## License

Internal project.
