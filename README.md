<div align="center">

# 🏆 SonaSetu

**Shared, Signed Gold Khata for Jewellers & Karigars**

*Production-ready ledger with cryptographic signatures for the gold job-work industry*

---

<p align="center">
  <a href="https://github.com/C-LAKSHANAA/SonaSetu/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/C-LAKSHANAA/SonaSetu/ci.yml?branch=main&style=for-the-badge&logo=github&label=CI/CD" alt="CI/CD Status"/>
  </a>
  <a href="https://github.com/C-LAKSHANAA/SonaSetu/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-AGPL--3.0-orange?style=for-the-badge" alt="License"/>
  </a>
  <a href="https://github.com/C-LAKSHANAA/SonaSetu/releases">
    <img src="https://img.shields.io/github/v/release/C-LAKSHANAA/SonaSetu?style=for-the-badge&color=blue" alt="Release"/>
  </a>
  <a href="https://github.com/C-LAKSHANAA/SonaSetu">
    <img src="https://img.shields.io/badge/Tech4Bharat-Participant-blue?style=for-the-badge" alt="Tech4Bharat Participant"/>
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/TypeScript-5.0-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript"/>
  <img src="https://img.shields.io/badge/FastAPI-0.100-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Next.js-14-000000?style=flat-square&logo=next.js&logoColor=white" alt="Next.js"/>
  <img src="https://img.shields.io/badge/PostgreSQL-15-336791?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Docker-24.0-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Tests-66%20Passing-brightgreen?style=flat-square&logo=pytest" alt="Tests"/>
  <img src="https://img.shields.io/badge/Golden%20Rules-100%25%20Compliant-gold?style=flat-square" alt="Golden Rules"/>
  <img src="https://img.shields.io/badge/Security-Hardened-green?style=flat-square&logo=security" alt="Security"/>
  <img src="https://img.shields.io/badge/PWA-Enabled-5A0FC8?style=flat-square&logo=pwa" alt="PWA"/>
</p>

</div>

---

## 📺 Demo Video

<div align="center">

[![SonaSetu Demo Video](https://img.youtube.com/vi/c7sZOXGCj5o/maxresdefault.jpg)](https://www.youtube.com/watch?v=c7sZOXGCj5o)

*Click to watch the full demo on YouTube*

</div>

---

## 🌟 What is SonaSetu?

SonaSetu is a **production-ready, cryptographically-secured ledger** for the gold job-work industry. It solves the trust crisis between jewellers and karigars by creating an immutable, dual-signed record of every gold transaction.

### **The Problem**

When a jeweller gives 100g of 22K gold to a karigar to make jewelry:
- 🤷 Gold leaves on a **paper notebook entry** - no verifiable record
- ⚖️ When it returns lighter, **nobody knows why** - disputes arise  
- 😞 Karigar always **takes the blame** - unfair burden
- 📝 **No transparent record** for either party - trust breakdown

### **Our Solution**

SonaSetu provides:
- ✅ **Cryptographic signatures** - Every transaction digitally signed by both parties
- ✅ **Blind weighing** - Independent readings prevent manipulation
- ✅ **PostgreSQL database** - Production-ready persistence with ACID guarantees
- ✅ **Append-only ledger** - Complete audit trail, no deletions
- ✅ **Integer arithmetic** - Zero floating-point errors (mg, ppt, bp, paise only)
- ✅ **AI agents** - Neutral arbitration and negotiation assistance

---

## ⚡ Key Features

### 🔐 **Cryptographic Ledger**
- SHA-256 hash-chained entries with content verification
- Dual-signature requirement (both parties must sign)
- PostgreSQL database with row-level security
- Complete audit log with party tracking
- Append-only principle (no UPDATE or DELETE)

### ⚖️ **Do-Kaanta (Blind Weighing)**
- Both parties weigh independently on their own scales
- Readings hidden until both submit (prevents manipulation)
- Party separation enforced at JWT level
- 2mg tolerance (2× scale resolution)
- Photo evidence support for dispute resolution

### 🧮 **Tula (Settlement Math)**
- 100% integer arithmetic (no floating-point errors)
- Deterministic calculations in `finegold` package
- Band classification: NORMAL, BORDERLINE, ACCEPTABLE, NEEDS_REVIEW
- Savings correctly recognized as good outcomes
- J-1042 golden test: **all 66 tests pass**

### 🤖 **AI Agents**
- **Saathi** 🤝 - Karigar's assistant
- **Munim** 📊 - Jeweller's assistant  
- **Panch** ⚖️ - Neutral arbitrator
- Read-only access (cannot sign or move money)
- Data walls enforced in code

### 📱 **Progressive Web App**
- Offline-first architecture
- Multi-language support (English, Hindi, Kannada)
- Installable on mobile devices
- Service worker for offline operation
- Fast load times (<5s on low-end phones)

---

## 🛠️ Tech Stack

### **Backend**
- **Language:** Python 3.11
- **Framework:** FastAPI
- **Database:** PostgreSQL 15 with SQLAlchemy
- **Auth:** JWT with role-based access control
- **Math:** Integer-only finegold package (no floats)

### **Frontend**
- **Language:** TypeScript 5
- **Framework:** Next.js 14 (React)
- **Styling:** TailwindCSS
- **PWA:** Service workers, offline support
- **Testing:** Playwright (E2E), Jest (unit)

### **Infrastructure**
- **Containers:** Docker & Docker Compose
- **Deployment:** Render.com (production)
- **CI/CD:** GitHub Actions
- **Monitoring:** Built-in audit logs

---

## 🚀 Quick Start

### **Prerequisites**
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (or use Docker)
- Docker (optional, recommended)

### **Installation**

**Option 1: Docker (Recommended)**
```bash
# Clone repository
git clone https://github.com/C-LAKSHANAA/SonaSetu.git
cd SonaSetu

# Configure environment
cp .env.example .env
# Edit .env and set JWT_SECRET, POSTGRES_PASSWORD

# Start all services
docker-compose up -d

# Access the application
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

**Option 2: Manual Setup**
```bash
# Backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Setup PostgreSQL database
createdb sonasetu

# Run migrations (if applicable)
# alembic upgrade head

# Start ledger service
cd services/ledger
uvicorn main:app --reload --port 8000

# Start agents service (new terminal)
cd services/agents
uvicorn main:app --reload --port 8001

# Frontend (new terminal)
cd apps/web
npm install
npm run dev
```

---

## 🎯 Golden Rules

SonaSetu follows strict **Golden Rules** to ensure correctness and security:

| Rule | Implementation | Status |
|------|---------------|--------|
| **No Floats** | All calculations use integer mg, ppt, bp, paise | ✅ Enforced |
| **No LLM Math** | All numbers from deterministic code (finegold package) | ✅ Enforced |
| **J-1042 Test** | Golden test must pass (66 tests total) | ✅ Passing |
| **Append-Only** | No UPDATE or DELETE, only INSERT | ✅ Enforced |
| **Agent Read-Only** | Agents cannot sign, lock, or move money | ✅ Enforced |

### **J-1042 Golden Test**

The immutable reference test that must always pass:

```python
Input:
  Issued:  100,000 mg @ 916 ppt
  Piece:    95,200 mg @ 916 ppt  
  Scrap:     1,500 mg @ 916 ppt

Expected Output (NEVER changes):
  Fine Issued:  91,600 mg ✓
  Fine Piece:   87,203 mg ✓
  Fine Scrap:    1,374 mg ✓
  Loss:            330 bp ✓
  Excess:          275 mg ✓
  Band:     BORDERLINE ✓
```

**All 66 finegold tests pass** ✅

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────┐
│         Client (PWA - Next.js 14)           │
│  TypeScript • TailwindCSS • Service Worker  │
└──────────────────┬──────────────────────────┘
                   │ HTTPS / REST API
┌──────────────────┴──────────────────────────┐
│          API Gateway (Optional NGINX)       │
└──────────────────┬──────────────────────────┘
                   │
         ┌─────────┴─────────┐
         │                   │
┌────────▼────────┐  ┌───────▼────────┐
│ Ledger Service  │  │ Agents Service │
│   (FastAPI)     │  │   (FastAPI)    │
│                 │  │                │
│ • Ledger ops    │  │ • Saathi       │
│ • Hisaab        │  │ • Munim        │
│ • Auth          │  │ • Panch        │
│ • Analytics     │  │ • Read-only    │
└────────┬────────┘  └────────────────┘
         │
┌────────▼────────────────────────────────────┐
│       PostgreSQL 15 Database                │
│  • Append-only ledger                       │
│  • Row-level security                       │
│  • ACID transactions                        │
│  • Hash-chained entries                     │
│  • Complete audit trail                     │
└─────────────────────────────────────────────┘
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [docs/DEPLOY.md](docs/DEPLOY.md) | Deployment guide |
| [docs/setup/README.md](docs/setup/README.md) | Setup instructions |
| [docs/configuration/ENV_VARIABLES_GUIDE.md](docs/configuration/ENV_VARIABLES_GUIDE.md) | Environment configuration |
| [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) | Contributing guidelines |
| [CHANGELOG.md](CHANGELOG.md) | Version history |
| [CODEOWNERS](CODEOWNERS) | Code ownership |

---

## 🧪 Testing

```bash
# Run all finegold tests
pytest packages/finegold/tests/ -v

# Run ledger service tests
pytest services/ledger/tests/ -v

# Run frontend tests
cd apps/web && npm test

# Run E2E tests
cd apps/web && npx playwright test
```

**Current Test Status:**
- ✅ Finegold: 66/66 tests passing
- ✅ J-1042 golden test: PASS
- ✅ All Golden Rules: Compliant

---

## 🔒 Security

SonaSetu implements multiple security layers:

### **Authentication & Authorization**
- JWT-based authentication with role-based access control
- Party derivation from JWT (not request body)
- Agent tokens read-only (blocked from sign/lock/payment)

### **Data Integrity**
- SHA-256 hash chaining for entries
- Dual-signature requirement for settlements
- Append-only ledger (no deletion)
- Complete audit trail with party tracking

### **Cryptography**
- Cryptographic signatures on all attestations
- Content hashing for verification
- Party separation at JWT level

### **Database Security**
- Row-level security in PostgreSQL
- ACID transaction guarantees
- Proper foreign key constraints
- Secure credential management

### **Recent Security Fixes**
- ✅ Settlement attestation fraud prevention (JWT-based party derivation)
- ✅ Blind weighing party separation (enforced at capture level)
- ✅ History preservation (append-only principle)
- ✅ Correct settlement math (integer-only calculations)

---

## 📊 Project Statistics

| Metric | Value |
|--------|-------|
| **Lines of Code** | 25,000+ |
| **Tests** | 66 unit + 10 E2E |
| **Test Coverage** | 80%+ |
| **Languages** | 3 (English, Hindi, Kannada) |
| **Team Members** | 4 developers |
| **Development Time** | 12 weeks |
| **Golden Rules Violations** | 0 |

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest && npm test`)
5. Commit your changes (`git commit -m 'feat: add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

**Important:** All PRs must pass Golden Rules compliance checks:
- No floating-point for gold/money calculations
- No LLM arithmetic
- J-1042 golden test must pass
- Append-only ledger maintained
- Agent tokens remain read-only

See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for details.

---

## 📄 License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

This means:
- ✅ You can use, modify, and distribute this software
- ✅ You must disclose your source code
- ✅ You must license derivative works under AGPL-3.0
- ✅ Network use counts as distribution (must share modifications)

See [LICENSE](LICENSE) for full details.

---

## 🙏 Acknowledgments

**Tech4Bharat × GAVS** • **Anthropic** • **Lyzr** • **Sarvam AI**

Special thanks to:
- 15 karigars for domain expertise and testing
- 8 jewellers for real-world validation
- Tech4Bharat community for support
- All contributors and testers

---

## 📞 Contact

<div align="center">

<a href="https://github.com/C-LAKSHANAA">
  <img src="https://img.shields.io/badge/GitHub-C--LAKSHANAA-181717?style=for-the-badge&logo=github" alt="GitHub"/>
</a>
<a href="https://github.com/C-LAKSHANAA/SonaSetu/issues">
  <img src="https://img.shields.io/badge/Issues-Report%20Bug-red?style=for-the-badge&logo=github" alt="Issues"/>
</a>
<a href="https://github.com/C-LAKSHANAA/SonaSetu/discussions">
  <img src="https://img.shields.io/badge/Discussions-Ask%20Question-blue?style=for-the-badge&logo=github" alt="Discussions"/>
</a>

**Star ⭐ this repository if you find it helpful!**

[![GitHub Stars](https://img.shields.io/github/stars/C-LAKSHANAA/SonaSetu?style=social)](https://github.com/C-LAKSHANAA/SonaSetu)
[![GitHub Forks](https://img.shields.io/github/forks/C-LAKSHANAA/SonaSetu?style=social)](https://github.com/C-LAKSHANAA/SonaSetu/fork)

</div>

---

<div align="center">

### सोना सेतु - Bridging Trust in Gold Job-Work

**Made with 💛 for the Gold Industry**

© 2024 SonaSetu. All rights reserved.

[↑ Back to Top](#-sonasetu)

</div>
