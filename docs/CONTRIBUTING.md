# Contributing to SonaSetu

<div align="center">
  <img src="../assets/logo.svg" alt="SonaSetu Logo" width="120"/>
</div>

Thank you for considering contributing to **SonaSetu**! We welcome contributions from the community.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Pull Request Process](#pull-request-process)
- [Golden Rules](#golden-rules)

---

## Code of Conduct

This project adheres to a Code of Conduct. By participating, you are expected to uphold this code.

### Our Standards

- **Be Respectful** - Treat everyone with respect
- **Be Inclusive** - Welcome diverse perspectives
- **Be Professional** - Focus on constructive feedback
- **Be Patient** - Help newcomers learn

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- Git

### Fork & Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR_USERNAME/SonaSetu.git
cd SonaSetu

# Add upstream remote
git remote add upstream https://github.com/C-LAKSHANAA/SonaSetu.git
```

### Install Dependencies

```bash
# Backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd apps/web
npm install
cd ../..
```

### Run Tests

```bash
# Backend tests
pytest -q

# Frontend tests
cd apps/web && npm test
```

---

## Development Workflow

### 1. Create a Feature Branch

```bash
# Update your fork
git checkout main
git pull upstream main

# Create a feature branch
git checkout -b feature/your-feature-name
```

### 2. Make Changes

- Write clean, readable code
- Follow coding standards (see below)
- Add tests for new features
- Update documentation

### 3. Commit Changes

We use **Conventional Commits**:

```bash
# Format: <type>(<scope>): <subject>

git commit -m "feat(ledger): add settlement draft endpoint"
git commit -m "fix(web): resolve mobile layout issue"
git commit -m "docs: update API documentation"
```

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation changes
- `style` - Code style changes (formatting)
- `refactor` - Code refactoring
- `test` - Adding/updating tests
- `chore` - Maintenance tasks

### 4. Push & Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

---

## Coding Standards

### Python (Backend)

- **Style Guide:** PEP 8
- **Formatter:** Black
- **Linter:** Flake8
- **Type Hints:** Use type hints for all functions

```python
# Good
def calculate_fine_gold(weight_mg: int, purity_ppt: int) -> int:
    """Calculate fine gold in milligrams."""
    return (weight_mg * purity_ppt) // 1000

# Bad
def calculate_fine_gold(weight, purity):
    return weight * purity / 1000  # Uses float!
```

**Run linters:**
```bash
black .
flake8 services/ packages/
mypy services/ packages/
```

### TypeScript (Frontend)

- **Style Guide:** Airbnb TypeScript
- **Formatter:** Prettier
- **Linter:** ESLint

```typescript
// Good
interface Settlement {
  id: string;
  issuedFineMg: number;  // Integer, not float
  status: SettlementStatus;
}

// Bad
interface settlement {
  id: string,
  issued_fine: number  // snake_case, could be float
  status: string
}
```

**Run linters:**
```bash
cd apps/web
npm run lint
npm run format
```

---

## Testing Guidelines

### Backend Tests (pytest)

**Location:** `services/*/tests/`, `packages/*/tests/`

```python
# Test file: test_settlement.py
def test_settlement_calculation():
    """Test J-1042 golden test case."""
    result = calculate_settlement(
        issued_mg=100_000,
        purity_ppt=916,
        returned_piece_mg=95_200,
        returned_scrap_mg=1_500
    )
    
    assert result.fine_issued_mg == 91_600
    assert result.fine_piece_mg == 87_203
    assert result.fine_scrap_mg == 1_374
    assert result.loss_bp == 330
    assert result.excess_mg == 275
    assert result.band == "BORDERLINE"
```

**Run tests:**
```bash
# All tests
pytest -q

# Specific test
pytest packages/finegold/tests/test_core.py -v

# With coverage
pytest --cov=packages/finegold --cov-report=html
```

### Frontend Tests (Jest + Playwright)

**Location:** `apps/web/src/**/*.test.tsx`, `apps/web/e2e/*.spec.ts`

```typescript
// Unit test
describe('Settlement Component', () => {
  it('displays fine gold as integer', () => {
    const { getByText } = render(<Settlement fineMg={91600} />);
    expect(getByText('91,600 mg')).toBeInTheDocument();
    expect(getByText('91.6 g')).not.toBeInTheDocument(); // No floats!
  });
});

// E2E test (Playwright)
test('complete settlement workflow', async ({ page }) => {
  await page.goto('/settlements/new');
  await page.fill('[name="issuedMg"]', '100000');
  await page.click('button[type="submit"]');
  await expect(page.locator('.fine-gold')).toContainText('91,600 mg');
});
```

**Run tests:**
```bash
cd apps/web

# Unit tests
npm test

# E2E tests
npm run e2e

# With UI
npm run e2e:ui
```

---

## Pull Request Process

### Before Submitting

1. ✅ All tests pass locally
2. ✅ Code follows style guidelines
3. ✅ Documentation updated (if needed)
4. ✅ Golden Rules verified (see below)
5. ✅ Commits use Conventional Commits

### PR Checklist

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing
- [ ] Unit tests pass
- [ ] E2E tests pass
- [ ] Manual testing completed

## Golden Rules Compliance
- [ ] No floating-point for gold/money (integers only)
- [ ] No LLM arithmetic (deterministic code only)
- [ ] J-1042 golden test passes
- [ ] Append-only ledger maintained
- [ ] Agent tokens are read-and-draft only

## Screenshots (if applicable)
Add screenshots to show UI changes
```

### Review Process

1. **Automated Checks** - CI/CD pipeline runs (7 stages)
2. **Code Review** - At least 1 approval required
3. **Golden Rules Check** - Verified by reviewers
4. **CODEOWNERS Review** - Required for specific directories

### CODEOWNERS

| Person | Area | Responsibility |
|--------|------|----------------|
| Person A | Ledger | `services/ledger/`, `packages/finegold/`, `contracts/` |
| Person B | Agents | `services/agents/`, `packages/prompts/` |
| Person C | Web | `apps/web/` |
| Person D | Infra | `docs/`, `.github/`, `infra/`, tests/e2e/ |

**Contracts require ALL FOUR approvals!**

---

## Golden Rules

**These rules are NEVER violated. PRs that break them will be rejected.**

### 1. No Floating-Point for Gold/Money

❌ **Wrong:**
```python
fine_gold = weight * purity / 1000  # Returns float!
```

✅ **Correct:**
```python
fine_gold_mg = (weight_mg * purity_ppt) // 1000  # Integer division
```

### 2. No LLM Arithmetic

❌ **Wrong:**
```python
prompt = f"Calculate fine gold for {weight}g at {purity} purity"
result = llm.query(prompt)  # LLM does math!
```

✅ **Correct:**
```python
fine_mg = finegold.calculate_fine_gold(weight_mg, purity_ppt)  # Deterministic
```

### 3. J-1042 Golden Test

The **J-1042 golden test** must always pass:

```python
def test_j1042_golden():
    # Issued: 100,000 mg @ 916 ppt
    # Returned: Piece 95,200 mg, Scrap 1,500 mg @ 916 ppt
    result = validate_settlement(
        issued_mg=100_000,
        purity_ppt=916,
        returned_piece_mg=95_200,
        returned_scrap_mg=1_500
    )
    
    assert result.fine_issued_mg == 91_600
    assert result.fine_piece_mg == 87_203
    assert result.fine_scrap_mg == 1_374
    assert result.loss_bp == 330
    assert result.excess_mg == 275
    assert result.band == "BORDERLINE"
```

### 4. Append-Only Ledger

❌ **Wrong:**
```sql
UPDATE ledger_entries SET amount = 5000 WHERE id = 123;  # NO UPDATES!
DELETE FROM ledger_entries WHERE id = 123;  # NO DELETES!
```

✅ **Correct:**
```sql
INSERT INTO ledger_entries (id, amount, previous_hash, signature) 
VALUES (...);  # Only INSERTs allowed
```

### 5. Agent Tokens Read-and-Draft Only

Agents can:
- ✅ GET endpoints (read data)
- ✅ POST `/draft` endpoints (create drafts)
- ✅ POST `/remind` endpoints (send reminders)

Agents cannot:
- ❌ POST `/attest` (sign/approve)
- ❌ POST `/lock` (finalize)
- ❌ POST `/payments` (make payments)

---

## Common Mistakes to Avoid

### 1. Using Floats for Gold

```python
# ❌ WRONG - Uses floats
weight_g = 100.5
fine_g = weight_g * 0.916

# ✅ CORRECT - Uses integers
weight_mg = 100_500  # Always store as milligrams
purity_ppt = 916     # Parts per thousand
fine_mg = (weight_mg * purity_ppt) // 1000
```

### 2. Forgetting Tests

Every new feature needs tests:

```python
# ❌ WRONG - No tests
def new_feature():
    # ... code ...
    pass

# ✅ CORRECT - With tests
def new_feature():
    # ... code ...
    pass

def test_new_feature():
    result = new_feature()
    assert result == expected_value
```

### 3. Breaking Golden Rules

Before submitting a PR, verify:

```bash
# Run golden test
pytest packages/finegold/tests/test_core.py::test_j1042_golden -v

# Check for floats in gold calculations
grep -r "float\|/\s*1000[^)]" packages/finegold/ services/ledger/

# Verify no LLM arithmetic
grep -r "llm.*calculate\|agent.*compute" services/
```

---

## Need Help?

- 📖 Read the [Documentation](../docs/)
- 💬 Ask in GitHub Discussions
- 🐛 Report bugs via GitHub Issues
- 📧 Email: lakshanaa.c@example.com

---

## License

By contributing, you agree that your contributions will be licensed under the **AGPL-3.0 License**.

---

<div align="center">
  <img src="../assets/logo.svg" alt="SonaSetu Logo" width="80"/>
  <p><strong>Thank you for contributing to SonaSetu!</strong></p>
</div>