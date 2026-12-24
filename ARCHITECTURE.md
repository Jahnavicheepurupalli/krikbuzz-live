# Krikbuzz Live Architecture

## System Overview
- **Frontend**: React 18 SPA (Vite, Tailwind CSS, React Router, Axios, native `WebSocket`).
- **Backend**: Flask 3 application factory (`app/__init__.py`) with Blueprints, Flask-JWT-Extended, Flask-CORS, Flask-Sock, and SQLAlchemy.
- **Database**: SQLite with foreign keys enabled (`PRAGMA foreign_keys=ON`), WAL mode, and busy timeout (30s).
- **AI Layer**: Official Groq Python SDK split into three focused services:
  - `commentary_service.py`: async per-ball commentary (never blocks WebSocket broadcasts).
  - `moderation_service.py`: synchronous pre-persistence chat moderation (returns 422 on rejection, 503 if unavailable).
  - `ask_match_service.py`: grounded Q&A using only verified facts queried from SQLite.

## Database Schema
- `users`: `id`, `name`, `email` (unique), `password_hash`, `role` (`fan`/`admin`), `created_at`
- `matches`: `id` (`demo`), `name`, `team_a`, `team_b`, `status`, `current_innings`, `total_runs`, `wickets`, `legal_balls`, `current_over`, `current_run_rate`, `created_at`
- `balls`: `id`, `match_id`, `seq` (unique per match), `innings`, `over_number`, `ball_number`, `batsman`, `bowler`, `runs`, `extras`, `extra_type`, `wicket`, `legal_delivery`, `dismissal_type`, `ai_commentary`, `created_at`
- `predictions`: `id`, `user_id`, `match_id`, `innings`, `over_number`, `bucket`, `actual_runs`, `points`, `status`, `created_at` (unique on `user_id, match_id, innings, over_number`)
- `chat_messages`: `id`, `user_id`, `match_id`, `message`, `moderation_status`, `created_at`

## WebSocket Replay/Live Sync
1. Client connects to `/ws?matchId=demo&since=100`.
2. Server registers the connection in `replaying = True` mode; any live ball broadcast during DB replay is appended to `conn.buffer`.
3. Server replays all DB balls with `seq > since` in ascending order, tracking `last_replayed_seq`.
4. `finish_replay()` atomically sets `replaying = False` and flushes buffered events with `seq > last_replayed_seq`.

## Deployment & Scaling Limitations
- SQLite on a single Render persistent disk (`/var/data/krikbuzz.db`) is designed for a **single-instance** deployment.
- Run Gunicorn with `-w 1 --threads 8` so only one simulator thread runs and all WebSocket clients share the same in-memory `ws_manager` registry.
- To scale horizontally in the future, migrate SQLite to PostgreSQL and replace the in-memory WebSocket registry / rate limiter with Redis pub/sub.
