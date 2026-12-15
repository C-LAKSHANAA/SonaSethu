# SonaSetu Documentation

This folder contains all project documentation, organized by topic.

## Quick Links

| Topic | Location |
|-------|----------|
| **Project Overview** | [`README.md`](../README.md) |
| **Project Structure** | [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) |
| **Deployment** | [`docs/deployment/`](deployment/) |
| **Setup** | [`docs/setup/`](setup/) |
| **Configuration** | [`docs/configuration/`](configuration/) |
| **CI/CD** | [`docs/ci-cd/`](ci-cd/) |
| **Status Reports** | [`docs/status/`](status/) |

## Documentation Structure

### deployment/
Deployment guides and instructions:
- **README.md** - Main deployment guide (Render.com)
- **DEPLOY_NOW.md** - Quick 5-minute deployment
- **RAILWAY_DEPLOY.md** - Detailed Railway deployment guide
- **DEPLOY_CHECKLIST.md** - Deployment checklist
- **DEPLOYMENT_GUIDE.md** - Complete deployment instructions

### setup/
Setup instructions:
- **README.md** - Quick 5-minute setup guide

### configuration/
Configuration documentation:
- **ENV_VARIABLES_GUIDE.md** - Environment variable setup guide
- **VARIABLES_SUMMARY.md** - Summary of all environment variables

### status/
Project status reports:
- **DEPLOYMENT_STATUS.md** - Deployment status
- **GO_LIVE_SUMMARY.md** - Go-live summary
- **PERSON_C_STATUS.md** - Person C (Frontend) status
- **C.md** - Status report for Person C
- **FINAL_STATUS.md** - Final project status

### ci-cd/
CI/CD documentation:
- **README.md** - CI/CD Pipeline Guide

### task4-reference/
Task reference materials:
- Various reference documents for Task 4 implementation

### contract-requests/
Contract change proposals and requests

### task-4-auth/
Authentication-related documentation for Task 4

### agents/
Internal documentation for the agents team (Person B):
- **LYZR_NOTES.md** - External API notes for Lyzr, Sarvam, WhatsApp
- **CONTRACT_PROPOSALS.md** - Contract change proposals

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