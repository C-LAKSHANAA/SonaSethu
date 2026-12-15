# SonaSetu Quick Reference Card

<div align="center">
  <img src="./assets/logo-horizontal.svg" alt="SonaSetu" width="400"/>
</div>

**One-page reference for developers**

---

## 🚀 Quick Start

```bash
# Clone & setup
git clone https://github.com/C-LAKSHANAA/SonaSetu.git
cd SonaSetu
cp .env.example .env

# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd apps/web && npm install

# Start all services
docker-compose up -d

# Access
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

---

## 🔑 Essential Commands

### Development
```bash
# Run tests
pytest -q                           # Backend
cd apps/web && npm test             # Frontend

# Run linters
black . && flake8                   # Python
cd apps/web && npm run lint         # TypeScript

# Start services
uvicorn main:app --reload           # Ledger API (8000)
cd apps/web && npm run dev          # Web (3000)
```

### Golden Test
```bash
# MUST pass before committing
pytest packages/finegold/tests/test_core.py::test_j1042_golden -v
```

---

## 📁 Directory Structure

```
├── apps/web/           # Next.js PWA (TypeScript)
├── services/ledger/    # Ledger API (FastAPI)
├── services/agents/    # AI Agents (FastAPI)
├── packages/finegold/  # Gold calculations (Python)
├── packages/prompts/   # Agent prompts
├── contracts/          # OpenAPI specs
├── docs/               # Documentation
└── assets/             # Logo & branding
```

---

## 🏆 Golden Rules

| Rule | Never Do | Always Do |
|------|----------|-----------|
| **No Floats** | `weight * 0.916` | `(weight_mg * 916) // 1000` |
| **No LLM Math** | `llm.calculate(...)` | `finegold.calculate(...)` |
| **J-1042 Test** | Skip test | Test must pass |
| **Append-Only** | `UPDATE`, `DELETE` | `INSERT` only |
| **Agent Read** | Attest/sign/pay | Read & draft only |

---

## 🔧 Key Technologies

| Layer | Stack |
|-------|-------|
| **Frontend** | Next.js 14 + TypeScript + TailwindCSS |
| **Backend** | FastAPI + PostgreSQL 15 + Redis |
| **AI** | Claude + Lyzr + Sarvam |
| **Blockchain** | SHA-256 + Ed25519 |
| **DevOps** | Docker + GitHub Actions |

---

## 📦 Important Packages

```python
# Backend
fastapi==0.100.0
sqlalchemy==2.0.0
pydantic==2.0.0
numpy==1.24.0        # Kalman filters
scipy==1.11.0        # WLS reconciliation

# Frontend
next@14
react@18
tailwindcss@3
@tanstack/react-query@5
```

---

## 🎯 Key Endpoints

### Ledger API (port 8000)
```
POST /auth/login            # Login with phone + PIN
GET  /me/account            # Get account balance
POST /settlements/draft     # Create settlement
POST /settlements/{id}/attest  # Sign settlement
GET  /jobs                  # List jobs
GET  /jobs/{id}             # Get job details
```

### Agents API (port 8001)
```
POST /agent-runs            # Run agent workflow
GET  /analytics/capacity    # Get capacity forecast
GET  /analytics/risk        # Get risk analysis
```

---

## 🧪 Testing

### Backend Tests
```bash
# All tests
pytest -q

# Specific module
pytest packages/finegold/tests/ -v

# With coverage
pytest --cov=packages/finegold --cov-report=html

# Golden test (MUST pass)
pytest packages/finegold/tests/test_core.py::test_j1042_golden -v
```

### Frontend Tests
```bash
cd apps/web

# Unit tests
npm test

# E2E tests
npm run e2e

# Accessibility tests
npm run test:a11y
```

---

## 🔐 Environment Variables

### Required
```env
POSTGRES_DB=sonasetu_ledger
POSTGRES_USER=ledger_user
POSTGRES_PASSWORD=<generate with: openssl rand -hex 32>
JWT_SECRET=<generate with: openssl rand -hex 32>
ENVIRONMENT=development
```

### Optional (AI features)
```env
ANTHROPIC_API_KEY=your_anthropic_key
LYZR_API_KEY=your_lyzr_key
SARVAM_API_KEY=your_sarvam_key
```

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl + K` | Command palette |
| `Ctrl + /` | Help overlay |
| `Ctrl + S` | Save draft |
| `Esc` | Close modal |
| `Ctrl + Enter` | Submit form |

---

## 🎨 Code Style

### Python
```python
# ✅ GOOD
def calculate_fine_gold(weight_mg: int, purity_ppt: int) -> int:
    """Calculate fine gold in milligrams."""
    return (weight_mg * purity_ppt) // 1000

# ❌ BAD
def calculate_fine_gold(weight, purity):
    return weight * purity / 1000  # Uses float!
```

### TypeScript
```typescript
// ✅ GOOD
interface Settlement {
  id: string;
  issuedFineMg: number;  // Integer
  status: SettlementStatus;
}

// ❌ BAD
interface settlement {
  id: string,
  issued_fine: number  // Could be float
  status: string
}
```

---

## 🐛 Common Issues

### "Database connection failed"
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Restart database
docker-compose restart postgres
```

### "J-1042 test failed"
```bash
# This is CRITICAL - never ignore!
# Check if you used floating-point division
grep -r "/\s*1000[^)]" packages/finegold/

# Run test with verbose output
pytest packages/finegold/tests/test_core.py::test_j1042_golden -vv
```

### "Module not found"
```bash
# Backend
pip install -r requirements.txt

# Frontend
cd apps/web && npm install
```

---

## 📚 Documentation Links

| Topic | Link |
|-------|------|
| **Main README** | [README.md](README.md) |
| **Contributing** | [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) |
| **Setup** | [docs/setup/README.md](docs/setup/README.md) |
| **Deployment** | [docs/deployment/README.md](docs/deployment/README.md) |
| **CI/CD** | [docs/ci-cd/README.md](docs/ci-cd/README.md) |
| **Changelog** | [CHANGELOG.md](CHANGELOG.md) |

---

## 🤝 Contributing

```bash
# 1. Fork & clone
git clone https://github.com/YOUR_USERNAME/SonaSetu.git

# 2. Create branch
git checkout -b feature/your-feature

# 3. Make changes & test
pytest -q && cd apps/web && npm test

# 4. Commit (use Conventional Commits)
git commit -m "feat: add new feature"

# 5. Push & create PR
git push origin feature/your-feature
```

---

## 📞 Get Help

- 📖 [Full Documentation](docs/)
- 🐛 [Report Bug](https://github.com/C-LAKSHANAA/SonaSetu/issues)
- 💬 [Discussions](https://github.com/C-LAKSHANAA/SonaSetu/discussions)
- 📧 lakshanaa.c@example.com

---

## 🏆 Golden J-1042 Test Values

**Input:**
- Issued: 100,000 mg @ 916 ppt
- Returned Piece: 95,200 mg @ 916 ppt
- Returned Scrap: 1,500 mg @ 916 ppt

**Expected Output:**
- Fine Issued: **91,600 mg**
- Fine Piece: **87,203 mg**
- Fine Scrap: **1,374 mg**
- Loss: **330 bp**
- Excess: **275 mg**
- Band: **BORDERLINE**

**These numbers must NEVER change!**

---

<div align="center">
  <img src="./assets/logo.svg" alt="SonaSetu" width="80"/>
  <p><strong>Print & pin this to your desk! 📌</strong></p>
</div>