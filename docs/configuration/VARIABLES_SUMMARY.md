═══════════════════════════════════════════════════════════════════════════════
                    🔐 ALL ENVIRONMENT VARIABLES - WHERE TO GET
═══════════════════════════════════════════════════════════════════════════════

TOTAL: 8 Variables for Shared Variables section

═══════════════════════════════════════════════════════════════════════════════
#1 POSTGRES_DB (Fixed Value)
═══════════════════════════════════════════════════════════════════════════════

What: Database name for PostgreSQL
Where to get: Don't change - use this exact value
Value: sonasetu_ledger
Where to set: Railway → Shared Variables

POSTGRES_DB = sonasetu_ledger

═══════════════════════════════════════════════════════════════════════════════
#2 POSTGRES_USER (Fixed Value)  
═══════════════════════════════════════════════════════════════════════════════

What: Username to connect to database
Where to get: Don't change - use this exact value
Value: ledger_user
Where to set: Railway → Shared Variables

POSTGRES_USER = ledger_user

═══════════════════════════════════════════════════════════════════════════════
#3 POSTGRES_PASSWORD (GENERATE THIS - CRITICAL!)
═══════════════════════════════════════════════════════════════════════════════

What: Strong password for database security
Where to get: GENERATE using terminal command
How: Open terminal and run:

  openssl rand -hex 32

Result will look like:
  a7f9b2c5e1d4a8f6c9e2b5d8a1f4c7e3d5f9a1b8c2e4f6a9d1e3f5a7b9c

This is YOUR UNIQUE password - don't copy the example above!
Where to set: Railway → Shared Variables

POSTGRES_PASSWORD = <paste_your_generated_value_here>

⚠️ KEEP IT SAFE! Store in password manager

═══════════════════════════════════════════════════════════════════════════════
#4 JWT_SECRET (GENERATE THIS - CRITICAL!)
═══════════════════════════════════════════════════════════════════════════════

What: Secret key for signing authentication tokens
Where to get: GENERATE using terminal command
How: Open terminal and run:

  openssl rand -hex 32

Result will look like:
  f3e5d1b9a7c4f2e8d6b4a2f9e7c5d3b1a9f7e5d3c1b9a7f5e3d1c9b7a5f3

This is YOUR UNIQUE secret - don't copy the example above!
Where to set: Railway → Shared Variables

JWT_SECRET = <paste_your_generated_value_here>

⚠️ KEEP IT SAFE! Never share this key
⚠️ NEVER commit to GitHub
⚠️ Use different value for dev/staging/production

═══════════════════════════════════════════════════════════════════════════════
#5 ENVIRONMENT (Fixed Value)
═══════════════════════════════════════════════════════════════════════════════

What: Which environment this is running in
Where to get: Choose one value based on your deployment
Options:
  - production (for live/Railway)
  - development (for local testing)
  - staging (for pre-production)

For Railway deployment use:
  production

Where to set: Railway → Shared Variables

ENVIRONMENT = production

═══════════════════════════════════════════════════════════════════════════════
#6 LYZR_API_KEY (GET FROM DASHBOARD)
═══════════════════════════════════════════════════════════════════════════════

What: API key for Lyzr service (AI/LLM workflows)
Where to get:
  1. Visit: https://app.lyzr.ai
  2. Sign in or create account
  3. Go to: Dashboard → API Keys section
  4. Find or generate API key
  5. Copy the key value

Result will look like:
  lyzr_sk_abc123def456ghi789jkl

Where to set: Railway → Shared Variables

LYZR_API_KEY = <paste_from_lyzr_dashboard>

If you don't have account:
  → Sign up at https://app.lyzr.ai
  → Free tier available
  → May have rate limits

═══════════════════════════════════════════════════════════════════════════════
#7 SARVAM_API_KEY (GET FROM DASHBOARD)
═══════════════════════════════════════════════════════════════════════════════

What: API key for Sarvam service (AI/ML models)
Where to get:
  1. Visit: https://sarvam.ai
  2. Sign in or create account
  3. Go to: Developer Dashboard or API Keys section
  4. Find or generate API key
  5. Copy the key value

Result will look like:
  sarvam_key_xyz789mno456pqr123stu

Where to set: Railway → Shared Variables

SARVAM_API_KEY = <paste_from_sarvam_dashboard>

If you don't have account:
  → Sign up at https://sarvam.ai
  → Check if free tier available
  → May require payment

═══════════════════════════════════════════════════════════════════════════════
#8 ENVIRONMENT (Duplicate of #5 - Just confirming)
═══════════════════════════════════════════════════════════════════════════════

(See #5 above)

═══════════════════════════════════════════════════════════════════════════════
HOW TO SET IN RAILWAY - SHARED VARIABLES
═══════════════════════════════════════════════════════════════════════════════

Step-by-step:

1. Go to: https://railway.app/dashboard
2. Click your project (SonaSetu)
3. At top menu bar, look for: "Variables" button
4. Click: "Variables"
5. You should see section: "Shared Variables" or "Environments"
6. Click: "New Variable" or "+"
7. Add each variable:
   
   Variable Name: POSTGRES_DB
   Value: sonasetu_ledger
   Click: Add

   Variable Name: POSTGRES_USER
   Value: ledger_user
   Click: Add

   Variable Name: POSTGRES_PASSWORD
   Value: <paste_your_generated_password>
   Click: Add

   Variable Name: JWT_SECRET
   Value: <paste_your_generated_secret>
   Click: Add

   Variable Name: ENVIRONMENT
   Value: production
   Click: Add

   Variable Name: LYZR_API_KEY
   Value: <paste_from_lyzr>
   Click: Add

   Variable Name: SARVAM_API_KEY
   Value: <paste_from_sarvam>
   Click: Add

8. All 7 variables added ✓
9. Continue with deployment guide

═══════════════════════════════════════════════════════════════════════════════
QUICK REFERENCE - COPY THIS LIST
═══════════════════════════════════════════════════════════════════════════════

Before starting Railway deployment, fill this in:

POSTGRES_DB = sonasetu_ledger
POSTGRES_USER = ledger_user
POSTGRES_PASSWORD = __________________ (from: openssl rand -hex 32)
JWT_SECRET = __________________ (from: openssl rand -hex 32)
ENVIRONMENT = production
LYZR_API_KEY = __________________ (from: https://app.lyzr.ai)
SARVAM_API_KEY = __________________ (from: https://sarvam.ai)

═══════════════════════════════════════════════════════════════════════════════
WHAT NOT TO DO ❌
═══════════════════════════════════════════════════════════════════════════════

❌ DON'T use simple passwords like "password123"
❌ DON'T copy example values from this document
❌ DON'T commit variables to GitHub
❌ DON'T share JWT_SECRET or POSTGRES_PASSWORD
❌ DON'T use same secret for dev and production
❌ DON'T leave API keys in code
❌ DON'T check these into version control
❌ DON'T send in chat messages (screenshots)

═══════════════════════════════════════════════════════════════════════════════
WHAT TO DO ✅
═══════════════════════════════════════════════════════════════════════════════

✅ DO generate new random values using openssl
✅ DO save to password manager (1Password, Bitwarden, etc)
✅ DO use Railway's secret manager for storage
✅ DO rotate secrets periodically
✅ DO use different values for each environment
✅ DO keep backup of critical values
✅ DO verify variables are set before deployment
✅ DO test after deployment

═══════════════════════════════════════════════════════════════════════════════
AFTER RAILWAY DEPLOYMENT - TWO MORE VARIABLES
═══════════════════════════════════════════════════════════════════════════════

After all services are deployed and have URLs:

#8 NEXT_PUBLIC_API_URL (Get from Railway after deployment)
Where: sonasetu-web service → Variables
Value: Copy from sonasetu-ledger service → Public URL
Example: https://sonasetu-ledger-abc123.railway.app

#9 NEXT_PUBLIC_AGENTS_URL (Get from Railway after deployment)  
Where: sonasetu-web service → Variables
Value: Copy from sonasetu-agents service → Public URL
Example: https://sonasetu-agents-xyz789.railway.app

See DEPLOY_CHECKLIST.txt for exact timing (Step 7)

═══════════════════════════════════════════════════════════════════════════════
TOTAL TIMELINE
═══════════════════════════════════════════════════════════════════════════════

Before Railway (Do first):
  5 min - Generate POSTGRES_PASSWORD
  5 min - Generate JWT_SECRET
  5 min - Get LYZR_API_KEY
  5 min - Get SARVAM_API_KEY

During Railway deployment:
  2 min - Set all 7 Shared Variables
 10 min - Wait for deployment
  2 min - Set NEXT_PUBLIC_* URLs

Total: ~35 minutes to live deployment ✅

═══════════════════════════════════════════════════════════════════════════════
YOU'RE READY! 🚀
═══════════════════════════════════════════════════════════════════════════════

Next step: Follow DEPLOY_CHECKLIST.txt starting from Step 1

Good luck! 🎉
