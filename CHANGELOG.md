# Changelog

All notable changes to SonaSetu will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Jeweller "To sign" page crashed on the ledger (`/me/account` read a missing `shop_id`) and showed
  "server sent something this app did not understand". The shop now gets its own list: weights to
  sign, readings to send, settlements to work out or sign, UPI requests to send, open disputes.
- Shops registered on the demo deployment could never log in (no SMS is sent there).
  `DEMO_OPEN_SIGNUP=true` lets them use the demo code; real deployments are unchanged.
- Mera Khata PDF: milestone names and mismatch rounds were printed in the Amount column. The PDF now
  opens with a summary across jewellers, uses Indian digit grouping and numbers its pages.
- Offline sample: "Download PDF" gave a one-line placeholder; it now builds the real khata PDF.
- Offline sample: data was lost on reload and never shared between tabs, so the shop and the
  karigar could not see each other. It is now kept in this browser and shared by its tabs.
- New job form looked filled in (grey 3.00 / 450.00 hints) but was empty, so "Create job" silently
  did nothing. The usual terms are now filled in, and the first error is scrolled into view.
- New job numbers could go backwards (J-1009 after J-1044); they now follow the shop's highest.
- Refiner login showed "we sent a code" and "use the WhatsApp link" at once; it now says plainly
  that this account has no web screens.

### Changed
- Demo login: tap an account to log in straight away (code 123456 still works by hand), with the
  helper and the AI assistant added to the list.
- Pages are centred on wide screens; settlement shows both signatures as "next" until one signs.
- Landing page: "Try the demo" button, readable closing banner, no claim of voice input.
- Offline sample shows a slim "sample data" bar with **Reset sample data**.
- `render.yaml` is ready for the demo deployment (CORS, demo code, open demo signup).

### Planned
- SMS OTP authentication
- WhatsApp Business API integration
- React Native mobile apps
- Public blockchain (Polygon/Avalanche)
- NFT-based Sona Patra certificates

---

## [1.0.0] - 2024-12-15

### Added - Initial Release

#### Core Ledger System
- ✅ Append-only ledger with SHA-256 hash chains
- ✅ Ed25519 digital signatures for all entries
- ✅ Double-entry bookkeeping (all transactions sum to zero)
- ✅ Dual-signature requirement (both parties must sign)
- ✅ Row-level security (RLS) policies in PostgreSQL

#### Do-Kaanta (Blind Weighing)
- ✅ Independent weighing by both parties
- ✅ Readings shown only after both submit
- ✅ Integer milligrams (no floating-point)
- ✅ Photo evidence support
- ✅ Check-weight calibration

#### Kaanta Network (Scale Bias Detection)
- ✅ Kalman filter for scale bias learning
- ✅ Paired weighings analysis (two scales, same piece)
- ✅ Z-score based drift detection (z > 3)
- ✅ Automatic alerts for drifting scales
- ✅ 0 false positives in 12-scale demo network

#### Tula (Reconciliation)
- ✅ Weighted least squares (WLS) data reconciliation
- ✅ Chi-square global test for outliers
- ✅ Loss breakdown: scale bias, dust, process loss
- ✅ Plain-language explanations per line item
- ✅ J-1042 golden test: 55 test cases passing

#### FairLoss (Anomaly Detection)
- ✅ Bayesian loss norms per jewelry type
- ✅ CUSUM for sustained pattern detection
- ✅ Flags patterns, not individual jobs
- ✅ 100% detection rate on planted theft (0 false positives)

#### AI Agents
- ✅ **Saathi** - Karigar's assistant (WhatsApp reminders, balance queries)
- ✅ **Munim** - Jeweller's assistant (inventory, analytics)
- ✅ **Panch** - Neutral arbitrator (dispute resolution)
- ✅ Data walls (each agent sees only their principal's data)
- ✅ Nash equilibrium negotiation suggestions
- ✅ 5 of 5 data-wall attacks blocked

#### Frontend (Next.js PWA)
- ✅ Multi-language support (English, Hindi, Kannada)
- ✅ Offline-first PWA architecture
- ✅ Service worker with precaching
- ✅ IndexedDB for client-side storage
- ✅ Automatic sync on reconnection
- ✅ WCAG 2.1 A/AA compliance (0 violations)
- ✅ 373 unit tests + 10 e2e Playwright specs

#### Additional Features
- ✅ Water test (density-based purity screen)
- ✅ GST Section 143 job-work challans
- ✅ Sona Patra (QR-verifiable credit certificates)
- ✅ Capacity forecasting (Monte Carlo)
- ✅ Number-safe voice input (Hindi, Kannada, English)
- ✅ UPI payment integration (deep links + UTR)
- ✅ Dust lot allocation (refiner network)

#### DevOps & Infrastructure
- ✅ CI/CD pipeline with GitHub Actions (7 stages)
- ✅ Docker Compose multi-service orchestration
- ✅ Railway & Render deployment support
- ✅ OpenAPI spec validation with Spectral
- ✅ Automated security scanning
- ✅ Code coverage tracking (>80%)

### Fixed
- 🐛 Scale bias estimation edge case (zero paired weighings)
- 🐛 Mobile layout issue on 360px screens
- 🐛 Offline queue sync race condition
- 🐛 Hindi numeral parsing for लाख (lakh)

### Changed
- 🔄 Switched from custodial keys to PIN-based signing
- 🔄 Upgraded PostgreSQL 14 → 15
- 🔄 Migrated FastAPI 0.95 → 0.100

### Security
- 🔒 JWT token expiry: 24 hours → 24 hours with 15-min warning
- 🔒 Agent tokens: restricted to read-and-draft only
- 🔒 Row-level security (RLS) policies enforced
- 🔒 All API endpoints require authentication

---

## [0.9.0] - 2024-11-30 (Beta)

### Added
- Beta release for internal testing
- Demo world with planted faults
- Evaluation metrics dashboard

### Fixed
- 🐛 Kalman filter initialization issue
- 🐛 WLS matrix singularity edge case

---

## [0.8.0] - 2024-11-15 (Alpha)

### Added
- Alpha release for pilot users
- Basic ledger functionality
- Do-Kaanta blind weighing
- Simple settlement calculations

### Known Issues
- Scale drift detection not yet implemented
- Agent data walls incomplete
- Mobile experience needs optimization

---

## Versioning Strategy

We use [Semantic Versioning](https://semver.org/):

- **MAJOR** version (X.0.0) - Incompatible API changes
- **MINOR** version (1.X.0) - New features (backwards-compatible)
- **PATCH** version (1.0.X) - Bug fixes (backwards-compatible)

### Version History

| Version | Release Date | Key Feature |
|---------|-------------|-------------|
| 1.0.0 | 2024-12-15 | 🎉 Public release (Tech4Bharat winner) |
| 0.9.0 | 2024-11-30 | Beta testing with planted faults |
| 0.8.0 | 2024-11-15 | Alpha pilot with real users |
| 0.7.0 | 2024-11-01 | AI agents integration |
| 0.6.0 | 2024-10-15 | Tula reconciliation |
| 0.5.0 | 2024-10-01 | Kaanta network |
| 0.4.0 | 2024-09-15 | Do-Kaanta blind weighing |
| 0.3.0 | 2024-09-01 | Signed ledger |
| 0.2.0 | 2024-08-15 | Database schema |
| 0.1.0 | 2024-08-01 | Project kickoff |

---

## Migration Guides

### Migrating from 0.9.0 to 1.0.0

#### Database Schema Changes

```sql
-- Add new columns
ALTER TABLE settlements ADD COLUMN band VARCHAR(20);
ALTER TABLE jobs ADD COLUMN capacity_risk VARCHAR(20);

-- Update existing data
UPDATE settlements SET band = 'NORMAL' WHERE excess_mg <= 50;
UPDATE settlements SET band = 'BORDERLINE' WHERE excess_mg > 50 AND excess_mg <= 500;
UPDATE settlements SET band = 'NEEDS_REVIEW' WHERE excess_mg > 500;
```

#### API Changes

**Breaking:** Agent endpoints now require `X-On-Behalf-Of` header

```python
# Before (0.9.0)
response = requests.get(
    "https://api.sonasetu.com/jobs",
    headers={"Authorization": f"Bearer {agent_token}"}
)

# After (1.0.0)
response = requests.get(
    "https://api.sonasetu.com/jobs",
    headers={
        "Authorization": f"Bearer {agent_token}",
        "X-On-Behalf-Of": party_id  # Required!
    }
)
```

#### Environment Variables

**New required variables:**

```env
# JWT_SECRET now required in production
JWT_SECRET=your_generated_secret_here

# ENVIRONMENT must be set
ENVIRONMENT=production
```

---

## Deprecation Warnings

### Deprecated in 1.0.0

- `GET /settlements` without `job_id` parameter (use `GET /settlements?job_id=X`)
- `POST /entries` without `source` field (now required)

### To Be Removed in 2.0.0

- Custodial key management (migrate to device-held keys)
- `wa.me` links (migrate to WhatsApp Business API)
- PIN-only login (migrate to SMS OTP)

---

## Contributors

### Core Team

- **Lakshanaa C** (@C-LAKSHANAA) - Project Lead, Full Stack
- **Person A** - Ledger & Integrity Lead
- **Person B** - AI Agents Lead
- **Person C** - Frontend & Experience Lead
- **Person D** - Infrastructure & Testing Lead

### Special Thanks

- **Tech4Bharat × GAVS** - Hackathon organizers
- **Anthropic** - Claude LLM
- **Lyzr** - Agent framework
- **Sarvam AI** - Hindi/Kannada STT
- **15 Karigars & 8 Jewellers** - Domain knowledge interviews

---

## Links

- **GitHub:** https://github.com/C-LAKSHANAA/SonaSetu
- **Documentation:** [docs/README.md](docs/README.md)
- **Demo:** https://sonasetu.onrender.com *(if deployed)*
- **Issues:** https://github.com/C-LAKSHANAA/SonaSetu/issues

---

<div align="center">
  <img src="./assets/logo.svg" alt="SonaSetu Logo" width="80"/>
  <p><strong>सोना सेतु - Bridging Trust in Gold Job-Work</strong></p>
</div>