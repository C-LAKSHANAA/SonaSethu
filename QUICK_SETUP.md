# ⚡ Quick Setup - 5 Minutes

Fast-track guide to deployment.

---

## 🎯 What You Need (Get These First)

### 1. Generate 2 Secure Passwords

**Copy-paste this in Terminal:**
```bash
openssl rand -hex 32
openssl rand -hex 32
```

**Get two outputs like:**
```
a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4
```

**Save them:**
- First = `JWT_SECRET`
- Second = `POSTGRES_PASSWORD`

---

### 2. Get API Keys (from dashboards)

**Lyzr:**
- Go to https://app.lyzr.ai
- Login
- API Keys section
- Copy key

**Sarvam:**
- Go to https://sarvam.ai
- Login
- Developer Dashboard
- Copy key

---

## 🚀 Deploy in 5 Steps

### Step 1: Go to Railway (1 min)
```
https://railway.app
→ Sign up with GitHub
→ Authorize
```

### Step 2: Create Project (1 min)
```
Dashboard → "+ New Project"
→ "Deploy from GitHub repo"
→ Select: C-LAKSHANAA/SonaSethu
→ Click "Deploy"
```

### Step 3: Set Variables (2 min)

**Go to Project Settings → Variables → Shared Variables**

Add all these at once (available to all services):
```
POSTGRES_DB = sonasetu_ledger
POSTGRES_USER = ledger_user
POSTGRES_PASSWORD = <paste first password>
JWT_SECRET = <paste second password>
ENVIRONMENT = production
LYZR_API_KEY = <paste from Lyzr>
SARVAM_API_KEY = <paste from Sarvam>
```

Then for each service (in service settings):

**PostgreSQL Service:**
- Under "Plugins" → Link as PostgreSQL

**Ledger Service:**
- Under "Plugins" → Link PostgreSQL service

**Agents Service:**
- Under "Plugins" → Link PostgreSQL service

**Web Service:**
- Leave for now (update after deployment)

### Step 4: Wait (5-10 min)
```
Watch dashboard
All services go ACTIVE = done ✅
```

### Step 5: Update URLs (1 min)

After all services are ACTIVE:

**Get URLs:**
1. Click "sonasetu-ledger" → Copy "Public URL"
2. Click "sonasetu-agents" → Copy "Public URL"

**Update Web Service Variables:**
```
NEXT_PUBLIC_API_URL = <paste ledger URL>
NEXT_PUBLIC_AGENTS_URL = <paste agents URL>
```

---

## ✅ You're Done!

Access at: `https://sonasetu-web-[id].railway.app`

---

## 📚 More Help

- **Detailed guide:** See `ENV_VARIABLES_GUIDE.md`
- **Deployment help:** See `RAILWAY_DEPLOY.md`
- **Full instructions:** See `DEPLOYMENT_STATUS.md`

---

## 💾 Checklist

- [ ] Generated JWT_SECRET
- [ ] Generated POSTGRES_PASSWORD
- [ ] Got Lyzr API key
- [ ] Got Sarvam API key
- [ ] Created Railway account
- [ ] Deployed SonaSetu repo
- [ ] Set PostgreSQL variables
- [ ] Set Ledger variables + linked DB
- [ ] Set Agents variables + linked DB
- [ ] Waited for services to ACTIVE
- [ ] Copied ledger URL
- [ ] Copied agents URL
- [ ] Updated Web variables
- [ ] Testing at web URL

**When done: Share web URL with team!** 🎉
