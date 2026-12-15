# Release Process

This document describes the release process for SonaSetu.

## Git Tags

We use Git tags to mark releases. All tags follow [Semantic Versioning](https://semver.org/).

### Tag Format

```
v<MAJOR>.<MINOR>.<PATCH>[-<PRERELEASE>]
```

Examples:
- `v1.0.0` - Major release
- `v1.1.0` - Minor release (new features)
- `v1.1.1` - Patch release (bug fixes)
- `v2.0.0-beta.1` - Pre-release

### Creating Tags

```bash
# Create annotated tag
git tag -a v1.0.0 -m "Release v1.0.0: Initial public release"

# Push tag to remote
git push origin v1.0.0

# Push all tags
git push --tags
```

### Existing Tags

| Tag | Date | Description |
|-----|------|-------------|
| `v1.0.0` | 2024-12-15 | 🎉 Initial public release (Tech4Bharat winner) |
| `v0.9.0` | 2024-11-30 | Beta release with planted faults |
| `v0.8.0` | 2024-11-15 | Alpha pilot with real users |

## Release Checklist

Before creating a new release, ensure:

### 1. Code Quality
- [ ] All tests pass (`pytest -q` and `npm test`)
- [ ] No linting errors (`black .`, `flake8`, `npm run lint`)
- [ ] Code coverage ≥ 80%
- [ ] Golden J-1042 test passes

### 2. Documentation
- [ ] CHANGELOG.md updated with new version
- [ ] README.md updated (if needed)
- [ ] API documentation updated
- [ ] Migration guide written (for breaking changes)

### 3. Golden Rules Verification
- [ ] No floating-point for gold/money
- [ ] No LLM arithmetic
- [ ] J-1042 golden test passes (55 test cases)
- [ ] Append-only ledger maintained
- [ ] Agent tokens read-and-draft only

### 4. Security
- [ ] Security audit passed
- [ ] No hardcoded secrets
- [ ] Dependencies updated
- [ ] Vulnerability scan clean

### 5. Performance
- [ ] Load testing completed
- [ ] Performance benchmarks meet targets
- [ ] Database migrations tested

## Release Steps

### Step 1: Prepare Release Branch

```bash
# Checkout main and pull latest
git checkout main
git pull origin main

# Create release branch
git checkout -b release/v1.1.0
```

### Step 2: Update Version Numbers

Update version in:
- `pyproject.toml` (Python)
- `apps/web/package.json` (Frontend)
- `services/ledger/main.py` (API version)
- `services/agents/main.py` (API version)

```bash
# Example: Update pyproject.toml
sed -i 's/version = "1.0.0"/version = "1.1.0"/' pyproject.toml
```

### Step 3: Update CHANGELOG.md

```markdown
## [1.1.0] - 2024-12-20

### Added
- New feature X
- New feature Y

### Fixed
- Bug fix A
- Bug fix B

### Changed
- Improvement C
```

### Step 4: Run Full Test Suite

```bash
# Backend tests
pytest -q --cov=packages --cov=services

# Frontend tests
cd apps/web && npm test && npm run e2e

# Golden test
pytest packages/finegold/tests/test_core.py::test_j1042_golden -v
```

### Step 5: Create Release Commit

```bash
git add .
git commit -m "chore: bump version to 1.1.0"
git push origin release/v1.1.0
```

### Step 6: Create Pull Request

- Create PR from `release/v1.1.0` to `main`
- Ensure all CI/CD checks pass
- Get required approvals (CODEOWNERS)
- Merge PR

### Step 7: Create Git Tag

```bash
# Checkout main
git checkout main
git pull origin main

# Create annotated tag
git tag -a v1.1.0 -m "Release v1.1.0: <brief description>"

# Push tag
git push origin v1.1.0
```

### Step 8: Create GitHub Release

1. Go to https://github.com/C-LAKSHANAA/SonaSetu/releases/new
2. Select tag: `v1.1.0`
3. Release title: `SonaSetu v1.1.0`
4. Description: Copy from CHANGELOG.md
5. Attach artifacts (if any):
   - `sonasetu-v1.1.0.tar.gz`
   - Docker images
6. Click "Publish release"

### Step 9: Deploy to Production

```bash
# Deploy to Railway
railway up

# Or deploy to Render
render deploy
```

### Step 10: Announce Release

- Post on GitHub Discussions
- Update documentation site
- Notify users via email/WhatsApp
- Share on social media

## Hotfix Process

For urgent bug fixes:

```bash
# Create hotfix branch from main
git checkout main
git pull origin main
git checkout -b hotfix/v1.0.1

# Make fixes
# ... edit files ...

# Test
pytest -q

# Commit
git add .
git commit -m "fix: critical bug XYZ"

# Push and create PR
git push origin hotfix/v1.0.1
# Create PR to main

# After merge, tag immediately
git checkout main
git pull origin main
git tag -a v1.0.1 -m "Hotfix v1.0.1: Fix critical bug XYZ"
git push origin v1.0.1
```

## Rollback Process

If a release has critical issues:

### Option 1: Hotfix Forward

Preferred approach - fix the issue and release a new patch version.

```bash
git checkout -b hotfix/v1.1.1
# Fix issue
git commit -m "fix: resolve critical issue"
git push origin hotfix/v1.1.1
# Create PR, merge, tag v1.1.1
```

### Option 2: Revert Release

Only for catastrophic failures.

```bash
# Revert merge commit
git checkout main
git revert -m 1 <merge-commit-hash>
git push origin main

# Tag as reverted
git tag -a v1.1.0-reverted -m "Reverted v1.1.0 due to critical issue"
git push origin v1.1.0-reverted

# Deploy previous version
git checkout v1.0.0
# Deploy
```

## Pre-release Versions

For testing before official release:

### Alpha Releases
```bash
git tag -a v1.1.0-alpha.1 -m "Alpha release for internal testing"
git push origin v1.1.0-alpha.1
```

### Beta Releases
```bash
git tag -a v1.1.0-beta.1 -m "Beta release for pilot users"
git push origin v1.1.0-beta.1
```

### Release Candidates
```bash
git tag -a v1.1.0-rc.1 -m "Release candidate 1"
git push origin v1.1.0-rc.1
```

## Automated Release (GitHub Actions)

Trigger automated release on tag push:

```yaml
# .github/workflows/release.yml
name: Release

on:
  push:
    tags:
      - 'v*'

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Create Release
        uses: actions/create-release@v1
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        with:
          tag_name: ${{ github.ref }}
          release_name: Release ${{ github.ref }}
          draft: false
          prerelease: false
```

## Version Support Policy

| Version | Support Status | End of Support |
|---------|----------------|----------------|
| 1.x | ✅ Active | TBD |
| 0.9.x | 🛠️ Maintenance | 2025-03-01 |
| 0.8.x | ❌ End of Life | 2024-12-31 |

---

<div align="center">
  <img src="../assets/logo.svg" alt="SonaSetu Logo" width="80"/>
  <p><strong>Release with Confidence</strong></p>
</div>