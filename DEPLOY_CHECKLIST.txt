═════════════════════════════════════════════════════════════════════════════════
                      🚀 SONASETU DEPLOYMENT CHECKLIST
═════════════════════════════════════════════════════════════════════════════════

STATUS: PRODUCTION READY ✅

═════════════════════════════════════════════════════════════════════════════════
BEFORE YOU START - GET YOUR CREDENTIALS
═════════════════════════════════════════════════════════════════════════════════

☐ Generate JWT_SECRET
  Run: openssl rand -hex 32
  Save: (this is your encryption key - keep safe!)
  
☐ Generate POSTGRES_PASSWORD  
  Run: openssl rand -hex 32
  Save: (this is your database password - keep safe!)
  
☐ Get LYZR_API_KEY
  Visit: https://app.lyzr.ai → Dashboard → API Keys
  Copy: (paste in Railway Shared Variables)
  
☐ Get SARVAM_API_KEY
  Visit: https://sarvam.ai → Developer Dashboard → API Keys
  Copy: (paste in Railway Shared Variables)

═════════════════════════════════════════════════════════════════════════════════
STEP 1: CREATE RAILWAY ACCOUNT (1 minute)
═════════════════════════════════════════════════════════════════════════════════

☐ Go to https://railway.app
☐ Click "Sign up with GitHub"
☐ Authorize Railway
☐ Account created ✓

═════════════════════════════════════════════════════════════════════════════════
STEP 2: DEPLOY REPOSITORY (1 minute)
═════════════════════════════════════════════════════════════════════════════════

☐ Dashboard → "+ New Project"
☐ Click "Deploy from GitHub repo"
☐ Search for: C-LAKSHANAA/SonaSethu
☐ Select the repo
☐ Click "Deploy"
☐ Deployment started ✓

═════════════════════════════════════════════════════════════════════════════════
STEP 3: SET SHARED VARIABLES (2 minutes)
═════════════════════════════════════════════════════════════════════════════════

Go to: Dashboard → Your Project → "Variables" → "Shared Variables"

Add these 8 variables:

☐ POSTGRES_DB = sonasetu_ledger
☐ POSTGRES_USER = ledger_user
☐ POSTGRES_PASSWORD = [paste generated]
☐ JWT_SECRET = [paste generated]
☐ ENVIRONMENT = production
☐ LYZR_API_KEY = [paste from Lyzr]
☐ SARVAM_API_KEY = [paste from Sarvam]
☐ [Optional] Save as project-level to auto-inject

═════════════════════════════════════════════════════════════════════════════════
STEP 4: LINK DATABASE SERVICES (1 minute)
═════════════════════════════════════════════════════════════════════════════════

For LEDGER service:
☐ Click "sonasetu-ledger" service
☐ Click "Plugins" tab
☐ Click "Link PostgreSQL" (finds sonasetu-db)
☐ Select: sonasetu-db
☐ Linked ✓

For AGENTS service:
☐ Click "sonasetu-agents" service
☐ Click "Plugins" tab
☐ Click "Link PostgreSQL" (finds sonasetu-db)
☐ Select: sonasetu-db
☐ Linked ✓

═════════════════════════════════════════════════════════════════════════════════
STEP 5: WAIT FOR DEPLOYMENT (5-10 minutes)
═════════════════════════════════════════════════════════════════════════════════

Watch the Railway dashboard:

☐ sonasetu-db → Status: ACTIVE (or sleeping if idle)
☐ sonasetu-ledger → Status: ACTIVE
☐ sonasetu-agents → Status: ACTIVE
☐ sonasetu-web → Status: ACTIVE

If any service shows ERROR or FAILED:
  → Click service → Click "Logs" tab
  → Look for error message
  → Fix and redeploy

═════════════════════════════════════════════════════════════════════════════════
STEP 6: GET SERVICE URLS (1 minute)
═════════════════════════════════════════════════════════════════════════════════

For LEDGER service:
☐ Click "sonasetu-ledger"
☐ Copy "Public URL" (looks like: https://sonasetu-ledger-abc123.railway.app)
☐ Save as: LEDGER_URL

For AGENTS service:
☐ Click "sonasetu-agents"
☐ Copy "Public URL" (looks like: https://sonasetu-agents-xyz789.railway.app)
☐ Save as: AGENTS_URL

For WEB service:
☐ Click "sonasetu-web"
☐ Copy "Public URL" (this is your main app!)
☐ Save as: WEB_URL

═════════════════════════════════════════════════════════════════════════════════
STEP 7: UPDATE WEB SERVICE (1 minute)
═════════════════════════════════════════════════════════════════════════════════

Go to: sonasetu-web service

☐ Click "Variables" tab
☐ Add: NEXT_PUBLIC_API_URL = [paste LEDGER_URL]
☐ Add: NEXT_PUBLIC_AGENTS_URL = [paste AGENTS_URL]
☐ Save

(This tells the frontend where the APIs are)

═════════════════════════════════════════════════════════════════════════════════
STEP 8: VERIFY DEPLOYMENT (5 minutes)
═════════════════════════════════════════════════════════════════════════════════

Test each service:

☐ Ledger health: curl [LEDGER_URL]/health → should return {"status": "healthy"}
☐ Agents running: curl [AGENTS_URL]/health → should return {"status": "healthy"}
☐ Web loads: Visit [WEB_URL] in browser → should see login page

═════════════════════════════════════════════════════════════════════════════════
STEP 9: TEST GOLDEN RULES (5 minutes)
═════════════════════════════════════════════════════════════════════════════════

In the web interface:

☐ Sign in with any phone number
☐ Create new settlement
☐ Input: 100,000 mg gold @ 916 ppt purity
☐ Click "Calculate"
☐ Verify: Fine = 91,600 mg (NOT 91,600.00)
☐ Check: All numbers are integers (no decimals)
☐ Attest with two different users
☐ Verify: Status changes to LOCKED after both sign
☐ Check: Can't see agent-only operations

═════════════════════════════════════════════════════════════════════════════════
STEP 10: SHARE WITH TEAM (1 minute)
═════════════════════════════════════════════════════════════════════════════════

Send this URL to your team:

📱 [WEB_URL]

They can:
☐ Click the link
☐ Sign in with their phone
☐ Create settlements
☐ Test the system

═════════════════════════════════════════════════════════════════════════════════
✅ COMPLETE! YOU'RE LIVE
═════════════════════════════════════════════════════════════════════════════════

Summary of what you have:

🌐 Frontend:  [WEB_URL]
🔌 Ledger API: [LEDGER_URL]
🤖 Agents API: [AGENTS_URL]
💾 Database: PostgreSQL (Railway managed)

All services:
✅ Running on HTTPS
✅ Auto-scaling enabled
✅ 24/7 uptime
✅ Automatic backups
✅ Golden rules verified

═════════════════════════════════════════════════════════════════════════════════
TROUBLESHOOTING
═════════════════════════════════════════════════════════════════════════════════

Problem: "Cannot connect to database"
Solution: 
  → Check if sonasetu-db is ACTIVE
  → Verify linked in Ledger & Agents services
  → Check Database tab → Variables are set

Problem: "API not responding"
Solution:
  → Click service → Logs tab
  → Look for startup error
  → Check all required variables are set

Problem: "Web shows blank page"
Solution:
  → Open browser console (F12)
  → Check NEXT_PUBLIC_API_URL is correct
  → Verify API URLs in Web service variables

Problem: "Calculations show decimals"
Solution:
  → This violates golden rules
  → Check finegold package calculations
  → Verify no floating-point in backend
  → Report issue immediately

═════════════════════════════════════════════════════════════════════════════════
📚 HELP & DOCUMENTATION
═════════════════════════════════════════════════════════════════════════════════

For detailed help, see:

📄 QUICK_SETUP.md - Quick 5-minute guide
📄 RAILWAY_DEPLOY.md - Detailed deployment steps
📄 ENV_VARIABLES_GUIDE.md - Where to get each variable
📄 DEPLOYMENT_STATUS.md - Full status report

═════════════════════════════════════════════════════════════════════════════════
⏱️ TOTAL TIME: ~20-25 minutes
═════════════════════════════════════════════════════════════════════════════════

Time breakdown:
- Setup credentials: 2 min
- Create Railway account: 1 min
- Deploy repo: 1 min
- Set variables: 2 min
- Link databases: 1 min
- Wait for deployment: 10 min
- Get URLs & verify: 2 min
- Test golden rules: 5 min
- Share with team: 1 min

═════════════════════════════════════════════════════════════════════════════════
🎉 NEXT: MERGE PR #27 AND DEPLOY!
═════════════════════════════════════════════════════════════════════════════════

After merging PR #27:
1. Follow this checklist
2. Deploy to Railway
3. Test golden rules
4. Share with team
5. Celebrate! 🚀

═════════════════════════════════════════════════════════════════════════════════
