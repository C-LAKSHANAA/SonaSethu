# SonaSetu Deployment Checklist

## ✅ Pre-Deployment (Already Done)

- [x] Code complete and tested (26/26 golden tests passing)
- [x] All Dockerfiles created (ledger, agents, web)
- [x] docker-compose.yml configured
- [x] render.yaml created
- [x] All environment variables documented
- [x] Golden rules verified
- [x] CI/CD pipeline working (7/7 stages green)
- [x] Merged to main branch

## 🚀 Deployment Steps (Follow These)

### Step 1: Create Render Account (2 min)
- [ ] Go to https://render.com
- [ ] Sign up with GitHub
- [ ] Email confirmed

### Step 2: Deploy Blueprint (1 min)
- [ ] Go to https://dashboard.render.com
- [ ] Click "+ New" → "Blueprint"
- [ ] Select `C-LAKSHANAA/SonaSethu`
- [ ] Click "Create Blueprint"
- [ ] Render starts building automatically

### Step 3: Set Environment Variables (2 min)
While waiting for build, set these secrets:

In Render Dashboard, for each service, add:

**For all services:**
```
JWT_SECRET = [generate one]
POSTGRES_PASSWORD = [create strong password]
```

**For agents service:**
```
LYZR_API_KEY = [your API key]
SARVAM_API_KEY = [your API key]
```

**To generate JWT_SECRET:**
```bash
openssl rand -hex 32
# or
python3 -c "import secrets; print(secrets.token_hex(32))"
```

- [ ] JWT_SECRET set
- [ ] POSTGRES_PASSWORD set
- [ ] LYZR_API_KEY set
- [ ] SARVAM_API_KEY set

### Step 4: Wait for Deployment (5-10 min)
- [ ] Watch Render dashboard
- [ ] All services show "Live" status
- [ ] No errors in logs

### Step 5: Get URLs (1 min)
- [ ] Copy frontend URL: `https://sonasetu-web.onrender.com`
- [ ] Copy API URL: `https://sonasetu-ledger.onrender.com`
- [ ] Copy agents URL: `https://sonasetu-agents.onrender.com`

### Step 6: Test Deployment (5 min)

**Test Frontend:**
- [ ] Visit `https://sonasetu-web.onrender.com`
- [ ] See login page
- [ ] No errors in browser console

**Test API:**
- [ ] Visit `https://sonasetu-ledger.onrender.com/health`
- [ ] See `{"status": "healthy", "service": "ledger"}`

**Test API Docs:**
- [ ] Visit `https://sonasetu-ledger.onrender.com/docs`
- [ ] See OpenAPI Swagger UI

**Test Login Flow:**
- [ ] Go to frontend
- [ ] Click "Sign In"
- [ ] Enter phone number
- [ ] Check backend logs for OTP code
- [ ] Enter OTP
- [ ] Verify logged in

**Test Settlement:**
- [ ] Create a job
- [ ] Create a settlement
- [ ] Verify golden test calculations
- [ ] Attest settlement with both parties

### Step 7: Share with Team (1 min)
- [ ] Send frontend URL to team
- [ ] Send deployment guide link
- [ ] Send API docs link

## ✅ Post-Deployment

- [ ] All tests passing on live deployment
- [ ] No errors in Render logs
- [ ] Database migrations completed
- [ ] Users can login and settle transactions
- [ ] J-1042 golden test verified end-to-end

## 🎯 Success Criteria

Your deployment is successful when:

1. ✅ Frontend URL works (login page loads)
2. ✅ API health check passes
3. ✅ Users can login with magic link + OTP
4. ✅ Settlements can be created and attested
5. ✅ J-1042 golden calculations are correct
6. ✅ No errors in backend logs

## 📞 If Something Fails

1. Check Render logs (Dashboard → Service → Logs)
2. Verify all environment variables are set
3. Wait longer (builds can take 5-10 min)
4. Restart service in Render dashboard
5. Check GitHub code is latest (`main` branch)

## ⏱️ Total Time Estimate

| Step | Time |
|------|------|
| Account + Connect GitHub | 2 min |
| Deploy Blueprint | 1 min |
| Set Environment Variables | 2 min |
| Build & Deploy | 5-10 min |
| Test | 5 min |
| Share | 1 min |
| **TOTAL** | **~15-20 min** |

---

**Everything else is done. You just follow these steps! 🚀**
