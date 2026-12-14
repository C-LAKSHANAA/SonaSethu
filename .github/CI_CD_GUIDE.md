# CI/CD Pipeline Guide

This document describes the automated CI/CD pipeline for SonaSetu.

## Overview

The CI/CD system consists of two workflows:

1. **CI/CD Workflow** (`.github/workflows/ci.yml`) - Runs on every push and PR
2. **CD Workflow** (`.github/workflows/cd.yml`) - Runs on main branch pushes and tags

## CI/CD Workflow (`ci.yml`)

Runs automatically on:
- Every push to `main` branch
- Every push to `feat/**` branches
- Every pull request to `main`
- Nightly schedule (02:00 UTC)

### Pipeline Stages

#### Stage 1: Code Quality & Security
**Purpose:** Catch security issues and code quality problems early

- **Secret scan:** Detects hardcoded credentials, API keys, passwords
- **Credential scan:** Prevents hardcoded login credentials
- **Coverage:** Python 3.11

**Runs on:** All events

**Fails if:** Secrets or hardcoded credentials detected

#### Stage 2: Python Tests & Coverage
**Purpose:** Test all Python code (ledger, analytics, finegold)

- **finegold tests:** 55 test cases, J-1042 golden test mandatory
- **ledger tests:** When implemented
- **Coverage reports:** Uploaded to Codecov

**Runs on:** After quality checks pass

**Fails if:**
- Any test fails
- J-1042 golden test fails (critical)
- Coverage drops significantly

**Example output:**
```
✅ J-1042 GOLDEN TEST PASSED - All reference numbers verified
======================== 55 passed in 0.28s ========================
```

#### Stage 3: TypeScript Type Check & Lint
**Purpose:** Validate frontend code (apps/web)

- **Type checking:** `npm run type-check`
- **Linting:** `npm run lint`
- **Build:** `npm run build`

**Runs on:** After quality checks pass

**Continues on error:** Yes (warnings don't fail the build, but are reported)

#### Stage 4: Contract Validation
**Purpose:** Ensure API and database contracts are valid

- **OpenAPI spec validation:** Using Spectral
- **SQL schema validation:** Checks for table definitions
- **Coverage check:** Ensures minimum endpoint and table counts

**Runs on:** After quality checks pass

**Fails if:**
- OpenAPI spec is invalid
- SQL schema is malformed
- Endpoint count < 20 or table count < 10

#### Stage 5: Build & Artifacts
**Purpose:** Create distributable packages

- **finegold package:** Python wheel + sdist
- **Build report:** Summary of build
- **Artifacts storage:** GitHub Actions artifacts (30 days retention)

**Runs on:** Only if all previous stages succeed

**Outputs:**
- `finegold-dist/` - Python distribution files
- `build-report.md` - Build summary

#### Stage 6: Deployment Readiness Check (CD gate)
**Purpose:** Verify system is ready for deployment

- **Configuration check:** Validates Docker Compose
- **Deployment checklist:** Creates readiness report

**Runs on:** Only on `main` branch pushes

**Outputs:**
- `deployment-checklist.md` - Ready/not ready status

#### Stage 7: Failure Notification
**Purpose:** Report pipeline failures

- **Failure report:** Details of which stage failed
- **Logs link:** Direct link to GitHub Actions logs

**Runs on:** If any previous job fails

## CD Workflow (`cd.yml`)

Runs automatically on:
- Pushes to `main` branch (after CI passes)
- Git tags starting with `v` (e.g., `v1.0.0`)

### Pipeline Stages

#### Stage 1: Deploy to Staging
**Purpose:** Deploy latest `main` branch to staging environment

**When:** `main` branch push

**Steps:**
1. Verify build artifacts
2. Package code and configuration
3. Upload to staging server
4. Run smoke tests
5. Notify deployment

**Environment:** `staging` (https://staging.sonasetu.example.com)

**Requires:** GitHub environment secrets (SSH key, AWS credentials, etc.)

#### Stage 2: Integration Tests (Staging)
**Purpose:** Run E2E tests against staging environment

**When:** After staging deployment succeeds

**Tests:**
- Playwright E2E tests (if implemented)
- WhatsApp simulator tests (future)
- Full workflow testing

**Artifacts:**
- `e2e-test-report/` - HTML test report

#### Stage 3: Deploy to Production
**Purpose:** Deploy tagged release to production

**When:** Git tag `v*` is pushed (e.g., `git tag v1.0.0 && git push origin v1.0.0`)

**Steps:**
1. Extract version from tag
2. Verify release readiness
3. Blue-green deployment
4. Database migrations (if needed)
5. Health checks
6. Notify stakeholders

**Environment:** `production` (https://api.sonasetu.example.com)

**Requires:**
- GitHub environment secrets
- Manual approval (via GitHub)

#### Stage 4: Post-deployment Monitoring
**Purpose:** Monitor production for 1 hour after deployment

**When:** After production deployment succeeds

**Checks:**
- Error rate < 0.1%
- Latency p99 < 1s
- Database health
- Authentication operational

## GitHub Secrets & Environments

### Secrets Required

**Global (for all environments):**
```
CODECOV_TOKEN           # CodeCov coverage reporting
```

**Staging (`staging` environment):**
```
STAGING_SSH_KEY         # SSH key for staging server
STAGING_HOST            # Staging server hostname
STAGING_USER            # SSH username
STAGING_DB_PASSWORD     # Database password for staging
```

**Production (`production` environment):**
```
PROD_SSH_KEY            # SSH key for production server
PROD_HOST               # Production server hostname
PROD_USER               # SSH username
PROD_DB_PASSWORD        # Database password for production
SLACK_WEBHOOK_URL       # Slack notification webhook
```

### Setting Secrets

```bash
# Global secrets
gh secret set CODECOV_TOKEN --body "your-token"

# Environment secrets
gh secret set STAGING_SSH_KEY --env staging --body "$(cat ~/.ssh/id_rsa)"
gh secret set STAGING_HOST --env staging --body "staging.sonasetu.example.com"
gh secret set STAGING_USER --env staging --body "deploy"
gh secret set STAGING_DB_PASSWORD --env staging --body "..."

# Production (requires manual verification)
gh secret set PROD_SSH_KEY --env production --body "..."
# ... etc
```

## Running Tests Locally

Before pushing, run tests locally to catch issues early:

### Python Tests
```bash
# Run all Python tests
pytest services/ledger tests/ -v

# Run finegold tests only
pytest packages/finegold/tests/ -v

# Run with coverage
pytest packages/finegold/tests/ --cov=packages/finegold --cov-report=html

# Run golden test only
pytest packages/finegold/tests/test_core.py::TestValidateSettlement::test_j1042_golden_test -v
```

### TypeScript Tests
```bash
# Type check
cd apps/web && npm run type-check

# Lint
cd apps/web && npm run lint

# Build
cd apps/web && npm run build

# Run tests
cd apps/web && npm run test
```

### Contract Validation
```bash
# Install Spectral
npm install -g @stoplight/cli

# Validate OpenAPI spec
spectral lint contracts/openapi.yaml
```

## Workflow Status & Logs

### View Workflow Status
```bash
# List recent workflow runs
gh run list --repo C-LAKSHANAA/SonaSetu

# View specific run
gh run view <run-id>

# Watch workflow in real-time
gh run watch <run-id>
```

### Download Artifacts
```bash
# List artifacts from a run
gh run view <run-id> --json artifacts

# Download specific artifact
gh run download <run-id> -n finegold-dist
```

## Common Issues & Troubleshooting

### "Secrets detected" failure
**Cause:** Hardcoded API keys, passwords, or tokens

**Fix:**
1. Remove secret from code
2. Add to `.env.example` with placeholder
3. Set as GitHub secret
4. Use `os.environ.get('SECRET_NAME')`
5. Push and retry

### "J-1042 golden test failed"
**Cause:** Rounding or calculation error in finegold

**Fix:**
1. Check if `round_half_even` is being used
2. Verify all calculations use integer math
3. Run locally: `pytest packages/finegold/tests/test_core.py::TestValidateSettlement::test_j1042_golden_test -vv`
4. Debug with detailed output

### "TypeScript type errors" (non-blocking)
**Cause:** Type mismatches in frontend code

**Fix:**
1. Run `npm run type-check` locally
2. Fix type issues
3. Commit and push

### "OpenAPI spec validation failed"
**Cause:** Invalid YAML, missing required fields, or syntax errors

**Fix:**
1. Run locally: `spectral lint contracts/openapi.yaml`
2. Fix validation errors
3. Test with mock server: `make mock`
4. Commit and push

### "Build artifact missing"
**Cause:** Previous stage failed; artifacts not created

**Fix:**
1. Check which stage failed
2. Fix the underlying issue
3. Push again to retry

## Deployment Checklist

Before deploying to production, verify:

- ✅ All CI checks passed on main branch
- ✅ Code review completed
- ✅ Security audit passed
- ✅ Performance baseline established
- ✅ Database backups ready
- ✅ Rollback plan documented
- ✅ Monitoring alerts configured
- ✅ Team notified of deployment

## Rollback Procedure

If production deployment fails:

```bash
# Revert to previous tag
git checkout v1.0.0  # Previous stable version
git tag v1.0.1-hotfix
git push origin v1.0.1-hotfix

# This will trigger CD workflow with previous version
```

## Best Practices

1. **Keep tests fast:** Aim for < 5 minutes per stage
2. **Use caching:** Python pip, Node npm packages
3. **Fail fast:** Abort on first error unless continue-on-error is set
4. **Clear naming:** Use descriptive job names and step names
5. **Artifact retention:** Keep for 30 days (cost/benefit)
6. **Notifications:** Slack/email on failure
7. **Nightly builds:** Catch intermittent issues
8. **Golden test:** Always run J-1042 on every push
9. **Environment separation:** Staging != Production secrets
10. **Documentation:** Keep deployment guide updated

## Monitoring & Alerting

### Success Metrics

- **Build time:** < 10 minutes (target)
- **Test coverage:** > 80% (finegold, ledger)
- **Failure rate:** < 1% (after stabilization)
- **Mean time to recovery (MTTR):** < 15 minutes

### Alerts to Set Up

- Build fails 2+ times consecutively
- Test coverage drops below 75%
- Deployment takes > 20 minutes
- Production error rate > 1%
- Production latency p99 > 5s

## Future Enhancements

- [ ] Automated performance testing
- [ ] Load testing before production
- [ ] Database backup verification
- [ ] Canary deployments
- [ ] A/B testing support
- [ ] Automatic rollback on health check failure
- [ ] Slack integration for notifications
- [ ] Cost monitoring

---

**Last Updated:** 2024-12-13
**Maintained by:** Person A (Ledger & Integrity Lead)
