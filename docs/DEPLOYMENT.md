# RESQFLOW Cloud Deployment Guide (Free-Tier Compatible)

## 1. Database — Supabase (Free Tier)
1. Create a Supabase project.
2. Open **SQL Editor** and run `CREATE EXTENSION IF NOT EXISTS postgis;`.
3. Copy the **Transaction/Session Pooler** PostgreSQL connection string (`postgresql://...`).

## 2. Backend — Render (Free Web Service)
1. Connect your GitHub repository to Render.
2. Render automatically detects `render.yaml` (`runtime: docker`, `plan: free`, `healthCheckPath: /health`).
3. Set environment variables in the Render dashboard:
   - `DATABASE_URL`: Supabase PostgreSQL connection string
   - `CORS_ORIGINS`: `https://<your-vercel-domain>.vercel.app`
   - `GEMINI_API_KEY`: *(optional)* Google Gemini API key
   - `GEMINI_MODEL`: `gemini-2.5-flash`
4. Run initial migration & seed via Render Shell (or locally against `DATABASE_URL`):
   ```bash
   alembic upgrade head
   python -m scripts.seed
   ```

## 3. Frontend — Vercel (Hobby Free Tier)
1. Import the repository in Vercel and set **Root Directory** to `frontend`.
2. Set environment variables:
   - `NEXT_PUBLIC_API_URL`: `https://<your-render-service>.onrender.com`
   - `NEXT_PUBLIC_MAP_PROVIDER`: `maplibre` (or `google` if `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` is set with HTTP referrer restrictions)
3. Deploy.
