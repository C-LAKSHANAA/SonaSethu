# SonaSetu Project Structure

This document describes the organization of the SonaSetu repository.

## Directory Layout

```
sonasetu/
├── apps/              # Frontend applications
│   └── web/           # Next.js web application
├── contracts/         # API contracts and schemas
├── docs/              # Project documentation (this folder)
│   ├── agents/        # Agents service documentation
│   ├── configuration/ # Environment and configuration docs
│   ├── deployment/    # Deployment guides
│   ├── setup/         # Setup instructions
│   ├── status/        # Project status reports
│   └── task4-reference/ # Task reference materials
├── infra/             # Infrastructure-as-code
├── packages/          # Shared packages (finegold, prompts)
├── scripts/           # Utility scripts
├── services/          # Backend services
│   ├── agents/        # AI agents service
│   └── ledger/        # Ledger service
└── .kiro/             # Kiro agent configuration
```

## Documentation Structure

### docs/agents/
Internal documentation for the agents team (Person B):
- LYZR_NOTES.md - External API notes for Lyzr, Sarvam, WhatsApp
- CONTRACT_PROPOSALS.md - Contract change proposals

### docs/configuration/
Configuration documentation:
- ENV_VARIABLES_GUIDE.md - Environment variable setup guide
- VARIABLES_SUMMARY.md - Summary of all environment variables

### docs/deployment/
Deployment guides:
- README.md - Main deployment guide (Render.com)
- DEPLOY_NOW.md - Quick 5-minute deployment
- RAILWAY_DEPLOY.md - Detailed Railway deployment guide
- DEPLOY_CHECKLIST.md - Deployment checklist
- DEPLOYMENT_GUIDE.md - Complete deployment instructions

### docs/setup/
Setup instructions:
- README.md - Quick 5-minute setup guide

### docs/status/
Project status reports:
- DEPLOYMENT_STATUS.md - Deployment status
- GO_LIVE_SUMMARY.md - Go-live summary
- PERSON_C_STATUS.md - Person C (Frontend) status
- C.md - Status report for Person C
- FINAL_STATUS.md - Final project status

### docs/task4-reference/
Task reference materials for Task 4:
- Various reference documents for implementation

## Root Files

| File | Purpose |
|------|---------|
| README.md | Main project documentation |
| .env.example | Example environment variables |
| .python-version | Python version specification |
| Makefile | Common development commands |
| pyproject.toml | Python project configuration |
| requirements.txt | Python dependencies |
| CODEOWNERS | Code ownership definitions |
| build.sh | Build script |
| Procfile | Process definitions for deployment |

## Services

### apps/web
Next.js frontend application with:
- Multi-language support (English, Hindi, Kannada)
- PWA with offline support
- WCAG 2.1 A/AA accessibility compliance
- 373 unit tests + 10 e2e specs

### services/ledger
FastAPI-based ledger service:
- Append-only settlement proposals
- Finegold calculations (deterministic, no floats)
- Dual-signature attestation
- Analytics and document routers (Person D)

### services/agents
AI agents service:
- Saathi, Munim, Panch agents
- WhatsApp integration
- Ledger API client

## Teams

| Person | Area | Responsibility |
|--------|------|----------------|
| A | Ledger | services/ledger/, packages/finegold/, contracts/, infra/anchor/ |
| B | Agents | services/agents/, packages/prompts/ |
| C | Web | apps/web/ |
| D | Infra | services/ledger/app/analytics/, services/ledger/app/documents/, infra/, tests/e2e/, docs/, .github/ |

## Golden Rules

All code must follow:
1. **No floating-point** for gold/money (integers only: mg, ppt, bp, paise)
2. **No LLM arithmetic** (all numbers from deterministic code)
3. **J-1042 golden test** passes
4. **Append-only ledger** with no auto-approval
5. **Agent tokens** read-and-draft only (no attest/lock/payment endpoints)

## Testing

```bash
# Run all tests
pytest -q

# Run finegold tests
pytest packages/finegold/tests/ -v

# Run with coverage
pytest packages/finegold/tests/ --cov=packages/finegold --cov-report=html
```

## Deployment

See `docs/deployment/` for:
- Render.com deployment guide
- Railway deployment guide
- Environment variable setup
- CI/CD pipeline

---

**Last updated:** 2024-12-14