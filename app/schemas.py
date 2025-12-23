from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ScoreSubmit(BaseModel):
    game_id: str
    score: float


class LeaderboardEntry(BaseModel):
    username: str
    score: float
    rank: int


class LeaderboardResponse(BaseModel):
    game_id: str
    entries: List[LeaderboardEntry]


class RankResponse(BaseModel):
    game_id: str
    username: str
    score: float
    rank: int


class ReportQuery(BaseModel):
    start: date
    end: date
    limit: int = Field(10, ge=1, le=100)


class ReportResponse(BaseModel):
    game_id: str
    start: date
    end: date
    entries: List[LeaderboardEntry]
