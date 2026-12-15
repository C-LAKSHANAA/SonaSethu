# 🚀 SonaSetu - Deploy to Railway.app

## ✅ Why Railway Instead of Render?

- ✅ **Simpler**: No Blueprint schema validation headaches
- ✅ **Docker-first**: Uses docker-compose natively
- ✅ **Faster**: Usually deploys in 2-3 minutes
- ✅ **Cheaper**: Free tier available for testing
- ✅ **Better documentation**: Straightforward for multi-service apps

---

## 📋 Prerequisites

1. **GitHub account** (you have this)
2. **Railway account** (free at https://railway.app)
3. **This repo pushed to GitHub** (already done)

---

## 🎯 Deploy in 10 Minutes

### Step 1: Create Railway Account (1 min)
```
Go to: https://railway.app
Click: "Sign up with GitHub"
Authorize Railway to access your GitHub repos
```

### Step 2: Create New Project (1 min)
```
Dashboard → "+ New Project"
Click: "Deploy from GitHub repo"
Select: C-LAKSHANAA/SonaSethu
Click: "Deploy"
```

### Step 3: Set Environment Variables (2 min)
Railway will auto-detect `docker-compose.yml` and create services.

**BEST: Use Shared Variables (available to all services)**

Go to: Dashboard → Your Project → "Variables" tab → "Shared Variables"

Add these (all services can access):
```
POSTGRES_DB = sonasetu_ledger
POSTGRES_USER = ledger_user
POSTGRES_PASSWORD = [generate secure password]
JWT_SECRET = [generate: openssl rand -hex 32]
ENVIRONMENT = production
LYZR_API_KEY = [your API key from Lyzr]
SARVAM_API_KEY = [your API key from Sarvam]
```

Then for each service, just ensure they're **linked**:

**PostgreSQL Service:**
- Variables inherited from shared ✅
- Already configured for database

**Ledger Service:**
- Click "Plugins" → Link PostgreSQL service
- Shared variables available ✅

**Agents Service:**
- Click "Plugins" → Link PostgreSQL service
- Shared variables available ✅

**Web Service (after deployment):**
- Add service-specific variables:
  - `NEXT_PUBLIC_API_URL` = URL from sonasetu-ledger
  - `NEXT_PUBLIC_AGENTS_URL` = URL from sonasetu-agents

### Step 4: Wait for Deployment (5-10 min)
```
Watch the Railway dashboard
All 4 services should go to "ACTIVE" status
Check logs if any service fails
```

### Step 5: Get URLs (1 min)
```
Dashboard → Each Service → "Public URL"

Frontend: https://sonasetu-web-[railway-id].railway.app
Ledger:   https://sonasetu-ledger-[railway-id].railway.app
Agents:   https://sonasetu-agents-[railway-id].railway.app
```

---

## 🔐 Security Notes

- ✅ All secrets managed in Railway dashboard (not in code)
- ✅ HTTPS auto-managed by Railway
- ✅ Database password protected
- ✅ JWT signing on every request
- ✅ Row-level security (RLS) enforced in PostgreSQL

---

## ✅ Verify Golden Rules After Deploy

Once deployed, test the J-1042 golden test:

```bash
# Frontend URL: https://sonasetu-web-[id].railway.app
# API: https://sonasetu-ledger-[id].railway.app

# 1. Create test settlement (100k mg @ 916 ppt)
# 2. Verify fine = 91,600 mg (not 91,600.00)
# 3. Verify no floating-point in response
# 4. Check both signatures required (dual-attestation works)
# 5. Verify agent tokens cannot attest (read-only only)
```

---

## 📞 Troubleshooting

| Issue | Solution |
|-------|----------|
| PostgreSQL fails to start | Check POSTGRES_PASSWORD is set |
| Ledger can't connect to DB | Verify DATABASE_URL in Railway linking |
| Web shows blank page | Check NEXT_PUBLIC_API_URL is correct |
| Agent API fails | Verify LYZR_API_KEY and SARVAM_API_KEY are set |

---

## 🎉 You're Done!

**All services deployed and running.** Share the frontend URL with your team.

---

## Alternative: Local Docker Testing First

If you want to test locally before deploying to Railway:

```bash
cd /path/to/SonaSethu

# Start all services
docker-compose up

# Services available at:
# Frontend: http://localhost:3000
# Ledger:   http://localhost:8000
# Agents:   http://localhost:8001
# Database: localhost:5432

# Run golden test
pytest services/ledger/tests/test_settlements.py::TestGoldenTest -v

# When done
docker-compose down
```

---

## Next Steps

1. ✅ Create Railway account
2. ✅ Connect GitHub repo
3. ✅ Deploy (10 minutes)
4. ✅ Test golden rules
5. ✅ Share with team
6. ✅ Celebrate! 🎉
