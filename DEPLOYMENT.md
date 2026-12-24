# Krikbuzz Live – Production Deployment Guide

Deploy the Flask backend to **Render** (with a persistent SQLite disk) and the React + Vite frontend to **Vercel**.

---

## 1. Repository Preparation
Your repository is already pushed to:
`https://github.com/Jahnavicheepurupalli/krikbuzz-live`

Verified ignored files (never committed):
- `backend/.env`, `frontend/.env`
- `*.db`, `*.db-wal`, `*.db-shm`, `backend/instance/`
- `.venv/`, `node_modules/`, `dist/`

---

## 2. Backend Deployment – Render

1. Go to [render.com](https://render.com) → **New +** → **Blueprint** (recommended, uses `render.yaml`) **or** **Web Service**.
2. Connect `Jahnavicheepurupalli/krikbuzz-live` (`main` branch).
3. Configure service settings (already defined in `render.yaml`):
   - **Environment**: Python
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn -w 1 --threads 8 -b 0.0.0.0:$PORT run:app`
   - **Health Check Path**: `/api/health`
   - **Persistent Disk**: Name `krikbuzz-data`, Mount Path `/var/data`, Size `1 GB`
4. **Why `-w 1 --threads 8`?**
   - Keeps a single SQLite writer process and one shared in-memory WebSocket registry (`ws_manager`) so all connected users receive live chat/ball broadcasts. Do **not** scale to multiple instances with SQLite.

### Render Environment Variables
Set these in **Render → Environment** (never commit secrets):

| Variable | Value / Notes |
|---|---|
| `FLASK_ENV` | `production` |
| `DATABASE_URL` | `sqlite:////var/data/krikbuzz.db` |
| `SECRET_KEY` | Generate strong random secret |
| `JWT_SECRET_KEY` | Generate strong random secret |
| `CORS_ORIGINS` | Your Vercel URL, e.g. `https://krikbuzz-live.vercel.app` (no trailing slash) |
| `GROQ_API_KEY` | Your Groq API key (rotate any previously exposed key) |
| `GROQ_MODEL` | `openai/gpt-oss-20b` |
| `GROQ_TIMEOUT_SECONDS` | `10` |
| `AI_COMMENTARY_ENABLED` | `false` (prevents background Groq quota exhaustion) |
| `CRICKET_PROVIDER` | `cricapi` |
| `CRICKET_API_KEY` | Your CricketData.org API key |
| `CRICKET_API_BASE_URL` | `https://api.cricapi.com/v1` |
| `CRICKET_CACHE_TTL_SECONDS` | `300` |
| `CRICKET_MAX_PAGES` | `3` |
| `SIMULATOR_ENABLED` | `false` (recommended in production) |
| `ADMIN_NAME` | `Admin` |
| `ADMIN_EMAIL` | Your admin email |
| `ADMIN_PASSWORD` | Strong admin password |

---

## 3. Frontend Deployment – Vercel

1. Go to [vercel.com](https://vercel.com) → **Add New → Project**.
2. Import `Jahnavicheepurupalli/krikbuzz-live`.
3. Configure project settings:
   - **Framework Preset**: `Vite`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. SPA routing fallback is already configured in `frontend/vercel.json`:
   ```json
   { "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }] }
   ```

### Vercel Environment Variables
Replace `<your-render-service>` with your actual Render backend hostname:

| Variable | Example Value |
|---|---|
| `VITE_API_URL` | `https://<your-render-service>.onrender.com` |
| `VITE_WS_URL` | `wss://<your-render-service>.onrender.com` |

> Never add `GROQ_API_KEY`, `CRICKET_API_KEY`, or JWT secrets to Vercel environment variables.

---

## 4. Connect Frontend ↔ Backend
After Vercel gives you the deployed URL (e.g. `https://krikbuzz-live.vercel.app`):
1. Go back to **Render → Environment** and set `CORS_ORIGINS=https://krikbuzz-live.vercel.app`.
2. Trigger a manual redeploy on Render (if needed) so CORS picks up the Vercel origin.

---

## 5. Post-Deployment Verification Checklist
1. Open `https://<render-url>/api/health` → expect `{"status": "ok"}`.
2. Open `https://<render-url>/api/matches/live` → confirm CricketData JSON response.
3. Open `https://<vercel-url>/live` → verify live matches load with zero CORS errors.
4. Open `https://<vercel-url>/schedule` → refresh the page (confirms SPA rewrite avoids 404).
5. Sign up / log in → open `/chat` in two browser tabs → verify live WebSocket (`wss://`) messaging.
6. Test `/ask-ai` (confirm grounded answer or honest `429` if Groq daily quota is reached).
