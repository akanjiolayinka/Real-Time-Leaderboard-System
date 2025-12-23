# Real-Time-Leaderboard-System

Minimal FastAPI backend that ranks users in real time using Redis sorted sets.

## Stack
- FastAPI
- Redis (sorted sets for leaderboards)
- JWT auth (PyJWT)
- passlib+bcrypt for password hashing

## Setup
1) Install dependencies
```
pip install -r requirements.txt
```
2) Configure Redis connection (choose one):
   
   **Option A: Redis Cloud**
   - Copy your Redis Cloud connection URL from the dashboard
   - Set in `.env`: `REDIS_URL=redis://:YOUR_PASSWORD@your-endpoint.redis-cloud.com:port/0`
   
   **Option B: Local Redis**
   - Run: `docker run -d -p 6379:6379 redis`
   - Or install Redis locally

3) Set environment variables in `.env`:
```
REDIS_URL=your-redis-connection-url
JWT_SECRET=your-secret-key
```

4) Start the API
```
uvicorn app.main:app --reload
```

### Frontend (React)
1) Install dependencies
```
cd frontend && npm install
```
2) Optionally set `VITE_API_URL` in `frontend/.env` to point at your FastAPI host. Defaults to `http://localhost:8000`.
3) Run the dev server
```
npm run dev
```
4) Visit the printed URL (default http://localhost:5173) to interact with the dashboard.

## Environment
Set these in `.env` file:
- `REDIS_URL` - Full Redis connection URL (recommended for Redis Cloud)
  - Example: `redis://:password@host:port/0`
- OR use individual settings:
  - `REDIS_HOST` (default: localhost)
  - `REDIS_PORT` (default: 6379)
  - `REDIS_PASSWORD` (leave empty for local Redis)
  - `REDIS_DB` (default: 0)
- `JWT_SECRET` - Set your own secret for production

## Endpoints
- POST /register — create user, returns JWT
- POST /login — authenticate, returns JWT
- POST /score — submit score (Bearer token), updates global and daily leaderboards
- GET /leaderboard/{game_id}/top?limit=10 — top N users
- GET /leaderboard/{game_id}/rank — caller rank and score
- POST /reports/{game_id}/top — body {start, end, limit} (YYYY-MM-DD) to fetch top players in range
- GET /health — basic check

Swagger docs at /docs when server is running.
