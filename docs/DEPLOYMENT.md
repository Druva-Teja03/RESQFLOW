# RESQFLOW Production Deployment Guide (Vercel Services + Supabase PostgreSQL)

RESQFLOW deploys as a **unified Vercel Services project** (`vercel.json` at repo root) connected to a **Supabase PostgreSQL + PostGIS** database.

## 1. Supabase Database Setup
1. Open your Supabase project → **SQL Editor** and run:
   ```sql
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```
2. Go to **Project Settings → Database → Connection String** and copy the **Transaction Pooler** URI (port `6543`).
3. Set `DATABASE_URL` locally in `backend/.env` (never commit `.env`):
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres
   DB_SSL=true
   DB_POOL_MODE=transaction
   ```
   *(SSL and `statement_cache_size=0` for PgBouncer transaction pooling are configured automatically in `app/core/config.py` and `app/db/session.py`.)*

## 2. Run Migrations & Seed (After Setting `DATABASE_URL`)
```bash
cd backend
alembic upgrade head
python -m scripts.seed
```
`scripts/seed.py` is idempotent and will not create duplicate roles, demo accounts, or baseline depots if executed multiple times.

## 3. Deploy on Vercel (Single Unified Project)
1. Import the GitHub repository in Vercel (Root Directory: `./`).
2. Add Environment Variables in Vercel Project Settings:
   - `DATABASE_URL`: Your Supabase Transaction Pooler URI
   - `JWT_SECRET_KEY`: Strong random secret (32+ chars)
   - `DB_SSL`: `true`
   - `DB_POOL_MODE`: `transaction`
   - *(Optional)* `GEMINI_API_KEY` & `GEMINI_MODEL=gemini-2.5-flash`
3. Deploy. Vercel routes `/api/(.*)` to `backend/main.py` and `/(.*)` to `frontend/`.
