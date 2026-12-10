# RESQFLOW Zero-Database Vercel Deployment Guide

RESQFLOW is configured for **zero-database hackathon deployment on Vercel** — no external database, Supabase project, or paid API keys are required.

## 1. Deploy Backend (`backend/`) as a Vercel Python Function
1. Import the GitHub repository in Vercel and create a project with **Root Directory** set to `backend`.
2. Vercel automatically uses `backend/vercel.json` and `backend/index.py` (which exports `app` from `app.main`).
3. **Environment Variables**: None are strictly required!
   - Optional: `JWT_SECRET_KEY` (recommended for production)
   - Optional: `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-2.5-flash` (falls back to deterministic `RULE_BASED` agents if omitted)
   - Optional: `DATABASE_URL` (falls back to `/tmp/resqflow_demo.db` seeded automatically on cold start if omitted)
4. Deploy and copy the backend URL (e.g. `https://resqflow-api.vercel.app`). Verify `GET /health` returns `{"status": "healthy", "database_mode": "zero_db_sqlite_demo"}`.

## 2. Deploy Frontend (`frontend/`) on Vercel
1. Import the same GitHub repository as a second Vercel project with **Root Directory** set to `frontend`.
2. Set **Environment Variable**:
   - `NEXT_PUBLIC_API_URL=https://resqflow-api.vercel.app`
3. Deploy and open your public demo URL!

## 3. Optional: Persistent PostgreSQL / Render
If you later want persistent storage across serverless cold starts, set `DATABASE_URL` to any PostgreSQL connection string (e.g., Supabase or Neon) and install `asyncpg` + `geoalchemy2`.
