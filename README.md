# Donadroid

Monorepo for Donadroid / Donaraid — a platform for 3D AI live streamers on
TikTok Live and YouTube Live.

## Repository layout

- `backend/` — Python 3.14 / FastAPI backend (SQLAlchemy async, Alembic,
  PostgreSQL, Redis, arq). Managed with `uv`; see `backend/pyproject.toml`.
- `frontend/` — Next.js 16 marketing site and interactive 3D Bolt demo.
  See `frontend/README.md` for routes, architecture, scripts and QA tools.

## Quick start

Backend:

```bash
cd backend
uv sync
uv run pytest
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000).
