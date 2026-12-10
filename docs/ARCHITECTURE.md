# RESQFLOW Architecture

## Overview
RESQFLOW is structured as a decoupled monorepo with a Next.js App Router frontend (`frontend/`) and an async FastAPI backend (`backend/`).

## Key Architectural Decisions
- **Database Portability**: SQLAlchemy 2.x async models use `Uuid` and a custom `GeoPoint` `TypeDecorator` (`Geometry('POINT', srid=4326)` on PostgreSQL/PostGIS; WKT `TEXT` on SQLite) alongside float `latitude`/`longitude` columns. This enables zero-config local development/testing on SQLite while supporting full PostGIS spatial indexing on Supabase PostgreSQL.
- **Free-Tier Cloud Compatibility**: Long-running background workers are avoided. Multi-agent workflows and simulation ticks are request-triggered and checkpointed in PostgreSQL so Render free-tier restarts preserve all operational state.
- **Real-Time Updates**: FastAPI Server-Sent Events (`/api/v1/events`) broadcast operational changes to connected clients, with TanStack Query polling as an automatic fallback.
- **Graceful Fallbacks**:
  - **AI**: Optional Google Gemini (`google-genai`) with automatic deterministic `RULE_BASED` fallback.
  - **Weather**: Open-Meteo REST API with in-memory last-known cache and `SIMULATED_FALLBACK`.
  - **Maps & Routing**: MapLibre GL JS + OpenStreetMap tiles (with optional `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` support) and deterministic road-graph risk scoring fallback.
