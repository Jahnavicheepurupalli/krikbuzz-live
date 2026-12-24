# Krikbuzz Live – Real-Time Cricket Match Centre with AI

A full-stack, mobile-first real-time cricket match centre built with **React + Vite + Tailwind CSS**, **Python Flask + Flask-Sock (native WebSockets)**, **SQLite (SQLAlchemy)**, and **Groq AI**.

## Features
- **Live Demo Match Simulator**: Runs continuously for match ID `demo`, generating a delivery every 3 seconds with accurate legal/illegal delivery rules (wides, no-balls, byes, leg-byes, wickets, overs, and run rate).
- **Native WebSocket Real-Time Updates**: `/ws?matchId=demo&since=N` with replay/live synchronization to prevent missed or duplicate deliveries on reconnect.
- **Predictions & Leaderboard**: Predict next over runs (`0-5`, `6-10`, `11+`). Exact = 10 pts, adjacent = 3 pts. Duplicate submissions blocked and overs locked once started.
- **AI-Moderated Fan Chat**: Real-time chat with 5 msg / 10s per-user rate limit and Groq AI moderation before saving/broadcasting.
- **Groq AI Commentary**: Short commentary generated asynchronously per ball without blocking live broadcasts.
- **Ask the Match AI**: Grounded Q&A strictly backed by SQLite match facts.
- **Auth & Roles**: JWT access tokens, bcrypt password hashing, `fan` and `admin` roles, protected admin dashboard and simulation endpoint.

## Quick Start

### Backend
```powershell
cd backend
.\.venv\Scripts\activate
copy .env.example .env   # then set your GROQ_API_KEY and secrets
python run.py
```

### Frontend
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

### Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## Deployment
- **Frontend (Vercel)**: Set `VITE_API_URL` and `VITE_WS_URL`. SPA fallback configured via `frontend/vercel.json`.
- **Backend (Render)**: Configured via `render.yaml` with a persistent disk at `/var/data` storing `/var/data/krikbuzz.db`. Runs a single Gunicorn worker (`-w 1 --threads 8`) so there is only one simulator instance and shared WebSocket registry.
