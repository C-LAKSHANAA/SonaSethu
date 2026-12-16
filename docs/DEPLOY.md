# Deploying SonaSetu

Two parts: the ledger API (Python, PostgreSQL) and the web app (Next.js).

Without the ledger API, the web app runs on its **offline sample data**: every screen works, but
the data stays in one browser (a second tab shares it, a second browser does not), only the
built-in example weights have worked-out numbers, and new shops cannot register. For judges,
deploy the API so the demo is the real ledger.

## 1. Ledger API on Render (free tier works for a demo)

1. render.com → **New** → **Blueprint** → pick this repository. It reads `render.yaml` and creates
   the PostgreSQL database and the `sonasetu-ledger` web service. The blueprint is already set up
   for the hackathon demo:
   - `CORS_ORIGINS` and `PUBLIC_WEB_URL` = `https://sona-setu-one.vercel.app` (change if your URL differs)
   - `SEED_DEMO=true`, `DEMO_LOGIN_CODE=123456`, `DEMO_OPEN_SIGNUP=true`, `SMS_PROVIDER=console`:
     demo accounts and shops registered on the demo log in with 123456; no SMS is sent.
2. Wait for the deploy, then open `https://<your-service>.onrender.com/health`. It should say `ok`.
   `/docs` lists every endpoint.

For real shops: set `SMS_PROVIDER=msg91` (with `MSG91_AUTH_KEY`, `MSG91_TEMPLATE_ID`) or `twilio`,
remove `DEMO_LOGIN_CODE` and `DEMO_OPEN_SIGNUP`, and set `SEED_DEMO=false`.

Free Render services sleep when idle; open `/health` a minute before a demo to wake it.

## 2. Web app on Vercel

1. Project settings → Root Directory: `apps/web`.
2. Settings → Environment Variables:
   - `NEXT_PUBLIC_API_BASE` = the Render URL from step 1 (no trailing slash)
   - `NEXT_PUBLIC_DEMO_MODE` = `true` for the demo deployment (shows the one-tap demo accounts)
3. Deployments → **Redeploy** (the variables are built into the app, so a redeploy is needed).

## 3. Check it like a judge would

- Open the site, **Try the demo**, tap **Ravi Jewellers, owner**. In a second browser or a private
  window, tap **Manjunath K., karigar**.
- Shop: Jobs → J-1043 → Issue gold → scale A, 50.000, 916 → Send my reading.
- Karigar: Mera Khata → "Send your own reading for J-1043" → 49.960. Both see the readings differ.
- Re-weigh: shop 50.000, karigar 50.001. Both sign. The job moves to "Weigh the finished piece".
- Shop: **To sign** lists everything waiting for the shop (J-1044 to work out, J-1042 to sign).
- J-1042: karigar picks "Deduct", signs; shop signs the same option; shop sends the UPI request for
  ₹39,196.25; karigar confirms he was paid. Karigar: **Download my full account (PDF)**.
- Register a new shop from the landing page; log in with 123456.

## Starting over

The demo data is only seeded into an empty database. To reset a demo, delete and recreate the
Render database (or point `DATABASE_URL` at a fresh one) and redeploy. On the offline sample,
use **Reset sample data** on the login page or in the yellow sample-data bar.
