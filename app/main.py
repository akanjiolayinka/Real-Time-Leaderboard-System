import uuid
from datetime import date, datetime, timedelta
from typing import List

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .auth import create_token, get_current_user, hash_password, verify_password
from .redis_client import close_redis, get_redis
from .schemas import (
    LeaderboardEntry,
    LeaderboardResponse,
    LoginRequest,
    RankResponse,
    RegisterRequest,
    ReportQuery,
    ReportResponse,
    ScoreSubmit,
    TokenResponse,
)

app = FastAPI(title="Real-Time Leaderboard")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_event() -> None:
    await close_redis()


def user_key(username: str) -> str:
    return f"user:{username}"


def leaderboard_key(game_id: str) -> str:
    return f"leaderboard:{game_id}"


def dated_leaderboard_key(game_id: str, day: date) -> str:
    return f"leaderboard:{game_id}:{day.isoformat()}"


async def ensure_user_exists(redis, username: str) -> None:
    exists = await redis.exists(user_key(username))
    if not exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "time": datetime.utcnow().isoformat()})


@app.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, redis=Depends(get_redis)) -> TokenResponse:
    key = user_key(payload.username)
    if await redis.exists(key):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")
    hashed = hash_password(payload.password)
    await redis.hset(key, mapping={"password": hashed})
    token = create_token(payload.username)
    return TokenResponse(access_token=token)


@app.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, redis=Depends(get_redis)) -> TokenResponse:
    key = user_key(payload.username)
    user_data = await redis.hgetall(key)
    if not user_data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not verify_password(payload.password, user_data.get("password", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_token(payload.username)
    return TokenResponse(access_token=token)


@app.post("/score", status_code=status.HTTP_202_ACCEPTED)
async def submit_score(
    payload: ScoreSubmit,
    redis=Depends(get_redis),
    username: str = Depends(get_current_user),
):
    await ensure_user_exists(redis, username)
    global_board = leaderboard_key(payload.game_id)
    today_board = dated_leaderboard_key(payload.game_id, date.today())
    # Increment score in global and daily leaderboards to keep both views updated.
    await redis.zincrby(global_board, payload.score, username)
    await redis.zincrby(today_board, payload.score, username)
    await redis.expire(today_board, int(timedelta(days=90).total_seconds()))
    return {"message": "Score accepted"}


@app.get("/leaderboard/{game_id}/top", response_model=LeaderboardResponse)
async def top_players(game_id: str, limit: int = 10, redis=Depends(get_redis)) -> LeaderboardResponse:
    limit = max(1, min(limit, 100))
    entries = await redis.zrevrange(leaderboard_key(game_id), 0, limit - 1, withscores=True)
    result: List[LeaderboardEntry] = []
    for idx, (username, score) in enumerate(entries, start=1):
        result.append(LeaderboardEntry(username=username, score=score, rank=idx))
    return LeaderboardResponse(game_id=game_id, entries=result)


@app.get("/leaderboard/{game_id}/rank", response_model=RankResponse)
async def user_rank(
    game_id: str,
    redis=Depends(get_redis),
    username: str = Depends(get_current_user),
) -> RankResponse:
    await ensure_user_exists(redis, username)
    rank = await redis.zrevrank(leaderboard_key(game_id), username)
    if rank is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No score for user")
    score = await redis.zscore(leaderboard_key(game_id), username)
    return RankResponse(game_id=game_id, username=username, score=score or 0.0, rank=rank + 1)


@app.post("/reports/{game_id}/top", response_model=ReportResponse)
async def report_top(
    game_id: str,
    query: ReportQuery,
    redis=Depends(get_redis),
) -> ReportResponse:
    if query.start > query.end:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid date range")

    day = query.start
    keys: List[str] = []
    while day <= query.end:
        key = dated_leaderboard_key(game_id, day)
        if await redis.exists(key):
            keys.append(key)
        day += timedelta(days=1)

    if not keys:
        return ReportResponse(game_id=game_id, start=query.start, end=query.end, entries=[])

    temp_key = f"tmp:report:{game_id}:{uuid.uuid4()}"
    await redis.zunionstore(temp_key, keys)
    await redis.expire(temp_key, 60)
    entries = await redis.zrevrange(temp_key, 0, query.limit - 1, withscores=True)
    result: List[LeaderboardEntry] = []
    for idx, (username, score) in enumerate(entries, start=1):
        result.append(LeaderboardEntry(username=username, score=score, rank=idx))

    return ReportResponse(game_id=game_id, start=query.start, end=query.end, entries=result)


@app.get("/")
async def root() -> JSONResponse:
    return JSONResponse({"service": "leaderboard", "docs": "/docs"})
