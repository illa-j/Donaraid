<p align="center">
  <img src="frontend/public/icons/icon-512.png" alt="Donaraid logo" width="128" />
</p>

<h1 align="center">Donaraid</h1>

Donaraid is a cloud platform for AI-powered 3D live streamers on TikTok Live and
YouTube Live. Creators bring a 3D character to life, connect their live channel,
and let viewers drive the show with gifts, subscriptions, and paid memberships.

## What it does

- **Characters & animations** — use ready-made 3D characters or generate a
  character from a prompt and input photo, then create custom animations.
- **Live interactivity** — map gifts, subscriptions, and paid subscriptions to
  animations, lines, cooldowns, and priorities.
- **OBS overlay** — connect the stream through a Browser Source with a secure
  overlay token; events are delivered in real time over WebSocket.
- **Wallet & payments** — Telegram Stars top-ups, credit balance, and a
  transaction ledger for generation and stream actions.
- **AI streamer tools** — chat reactions, voice, and 24/7 autopilot for live
  streams.

## Project layout

```text
backend/   FastAPI API, SQLAlchemy async models, repositories, Alembic migrations, tests
frontend/  Next.js app: landing page, auth, dashboard, and OBS overlay
infra/     Deployment and infrastructure configuration
```

## Stack

- **Backend:** Python 3.14, FastAPI, SQLAlchemy 2 (async), PostgreSQL, Redis,
  ARQ, Alembic, Pydantic, pytest.
- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS, Three.js.

## Quick start

```bash
# Backend
cd backend
cp .env.example .env
uv sync
uv run alembic -c src/adapters/database/alembic.ini upgrade head
uv run pytest

# Frontend
cd ../frontend
npm install
npm run dev
```

Open `http://localhost:3000` for the frontend.
