# Deploying SonaSetu

Two parts: the ledger API (Python, PostgreSQL) and the web app (Next.js).

## 1. Ledger API on Render (free tier works for a demo)

1. render.com, New, Blueprint, pick this repository. It reads `render.yaml` and creates the
   PostgreSQL database and the `sonasetu-ledger` web service.
2. Fill the two variables it asks for:
   - `CORS_ORIGINS`: your web app's URL, for example `https://sona-setu-one.vercel.app`
   - `DEMO_LOGIN_CODE`: `123456` for the hackathon demo, or leave empty for real shops
   - for real shops also set `SMS_PROVIDER=msg91` with `MSG91_AUTH_KEY` and `MSG91_TEMPLATE_ID`
3. Wait for the deploy, then open `https://<your-service>.onrender.com/health`. It should say `ok`.
   `/docs` lists every endpoint.

Free Render services sleep when idle; open `/health` a minute before a demo to wake it.

## 2. Web app on Vercel

1. Project settings, Root Directory: `apps/web`.
2. Environment variables:
   - `NEXT_PUBLIC_API_BASE` = the Render URL from step 1 (no trailing slash)
   - `NEXT_PUBLIC_DEMO_MODE` = `true` only for the demo deployment (shows the demo account picker)
3. Redeploy. The login page no longer says "no API base set".

## 3. Check it like a judge would

- Open the site in two browsers (or one normal and one private window).
- Browser A: 9000000001 (shop). Browser B: 9000000003 (karigar). Code 123456.
- Shop: Jobs, J-1043, choose scale A, enter 50.000, 916, Send my reading.
- Karigar: Mera Khata, "Send your own reading for J-1043", enter 49.960. Both see "Readings differ by 0.040 g".
- Re-weigh: shop 50.000, karigar 50.001. Both sign. The job moves to "Weigh the finished piece".
- J-1042: karigar opens the settlement, picks "Deduct", signs; shop signs (it can only sign the same option);
  shop creates the UPI request for Rs 39,196.25; karigar confirms he was paid.

## Starting over

The demo data is only seeded into an empty database. To reset a demo, delete and recreate the
Render database (or point `DATABASE_URL` at a fresh one) and redeploy.
