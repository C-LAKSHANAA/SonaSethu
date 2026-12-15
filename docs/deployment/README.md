# SonaSetu Deployment Guide - Render.com

## 🚀 Quick Start (5 Steps)

### Step 1: Create Render Account
1. Go to https://render.com
2. Click "Sign up"
3. Use GitHub account to sign up (easier)

### Step 2: Connect GitHub
1. After signing in, go to https://dashboard.render.com
2. Click **"+ New"** button (top right)
3. Select **"Blueprint"**
4. Choose repository: `C-LAKSHANAA/SonaSethu`
5. Click **"Create Blueprint"**

Render will automatically detect `render.yaml` and start building!

### Step 3: Set Environment Variables
While deployment is running, set these secrets in Render dashboard:

**Go to Dashboard → Your Service → Environment**

Add these variables:

```
JWT_SECRET=your_jwt_secret_here
LYZR_API_KEY=your_lyzr_api_key
SARVAM_API_KEY=your_sarvam_api_key
POSTGRES_PASSWORD=your_db_password
```

**To generate JWT_SECRET:**
```bash
# Option 1: Using OpenSSL (Mac/Linux)
openssl rand -hex 32

# Option 2: Using Python
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Copy the output and paste into `JWT_SECRET` field.

### Step 4: Wait for Deployment
- Render builds Docker images (~3-5 min)
- Creates database (~1 min)
- Runs migrations (~1 min)
- **Total time: ~5-10 minutes**

Check deployment status at https://dashboard.render.com

### Step 5: Get Your Public URLs
Once deployment is complete, you'll see:

```
✅ sonasetu-web.onrender.com       (Frontend - Share this!)
✅ sonasetu-ledger.onrender.com    (API)
✅ sonasetu-agents.onrender.com    (Agents)
```

**Share the frontend URL** with your team:
```
https://sonasetu-web.onrender.com
```

---

## ✅ What Gets Deployed

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | sonasetu-web.onrender.com | User login & settlement UI |
| **API** | sonasetu-ledger.onrender.com | Backend ledger service |
| **Agents** | sonasetu-agents.onrender.com | AI agent workflows |
| **Database** | Private (Render-managed) | PostgreSQL 15 |

---

## 🧪 Test After Deployment

### 1. Check Frontend
```
https://sonasetu-web.onrender.com
```
You should see the login page.

### 2. Check API Docs
```
https://sonasetu-ledger.onrender.com/docs
```
You should see the OpenAPI Swagger UI with all endpoints.

### 3. Test Magic Link Login
1. Go to frontend
2. Enter a phone number (any format)
3. You'll see the OTP code in backend logs (Render console)
4. Enter OTP to login

### 4. Create Settlement
1. After login, go to settlements
2. Create a new settlement
3. Test dual-signature attestation

---

## 📊 Deployment Environment

The deployment includes:

```
✅ PostgreSQL 15 database (append-only)
✅ FastAPI ledger service (Python 3.11)
✅ Lyzr agents service (Python 3.11)
✅ Next.js frontend (Node 18)
✅ All services on private network
✅ All endpoints protected with JWT auth
```

---

## 🔐 Security Notes

- JWT tokens expire after 24 hours
- All communication over HTTPS (Render-managed SSL)
- Database password stored as Render secret
- API keys stored as secrets (not in code)
- Row-level security (RLS) policies active

---

## 📱 Share with Team

Send this to others:

```
🌐 SonaSetu Deployment is LIVE!

Frontend: https://sonasetu-web.onrender.com

Test the system:
1. Click "Sign In"
2. Enter phone: +919876543210
3. OTP will be shown (check the demo)
4. Create a settlement
5. Verify dual-signature attestation

Backend API docs: https://sonasetu-ledger.onrender.com/docs
```

---

## 🆘 Troubleshooting

### "Build failed"
- Check Render logs (Dashboard → Service → Logs)
- Ensure `render.yaml` is in repo root
- Verify all Dockerfiles exist

### "Database connection error"
- Check `POSTGRES_PASSWORD` is set
- Wait for database to start (1-2 min)
- Restart services in Render dashboard

### "Pages showing 404"
- Wait for build to complete (5-10 min)
- Refresh browser
- Check Render logs for errors

### "Login not working"
- Check `JWT_SECRET` is set
- Verify backend is running (check API docs URL)
- Check browser console for errors

---

## 🎯 Next Steps (Optional)

After deployment works:

1. **Custom Domain**
   - Render → Settings → Custom Domain
   - Add your domain (optional)

2. **Monitoring**
   - Render → Logs (check for errors)
   - Alerts (optional premium feature)

3. **Scale**
   - Upgrade from free to paid tier if needed
   - Upgrade database plan if needed

---

## 📞 Support

If anything fails:
1. Check Render dashboard logs
2. Verify all environment variables are set
3. Check GitHub repo for latest code
4. Restart services in Render dashboard

**Last Updated:** 2024-12-14
