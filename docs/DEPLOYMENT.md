# RESQFLOW Unified Vercel Services Deployment Guide

RESQFLOW is configured as a **single-project polyglot monorepo** using **Vercel Services** (`vercel.json` at the repository root), with **zero mandatory external database** or paid API keys.

## How It Works
- `vercel.json` registers:
  - `frontend`: Next.js service (`root: "frontend/"`, `framework: "nextjs"`)
  - `backend`: FastAPI service (`root: "backend/"`, `entrypoint: "main:app"`)
- Public routing (`rewrites`):
  - `/api/*` → routed to `backend` (FastAPI)
  - `/(.*)` → routed to `frontend` (Next.js)
- Because both services share the same domain, the frontend calls relative `/api/v1/*` URLs in production with **zero CORS issues**.
- When `DATABASE_URL` is omitted, the FastAPI backend uses `/tmp/resqflow_demo.db` on Vercel and automatically initializes the schema + deterministic demo dataset on cold start.

## Deploy in 1 Project on Vercel
1. Push this repository to GitHub.
2. In Vercel, click **Add New → Project** and import the repository (keep **Root Directory** as `./`, the repo root).
3. **Environment Variables**: None are strictly required for the demo!
   - Optional: `JWT_SECRET_KEY` (recommended for production)
   - Optional: `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-2.5-flash` (falls back to deterministic `RULE_BASED` agents if omitted)
   - Optional: `DATABASE_URL` (for external PostgreSQL if desired)
4. Click **Deploy**.
   - Frontend loads at `https://<your-project>.vercel.app/`
   - Backend health check responds at `https://<your-project>.vercel.app/api/health`

## Local Development
- Unified with Vercel CLI: `vercel dev`
- Or separately:
  - Backend: `cd backend && uvicorn main:app --reload --port 8000`
  - Frontend: `cd frontend && npm run dev` (automatically targets `http://localhost:8000` in development mode when `NEXT_PUBLIC_API_URL` is unset).
