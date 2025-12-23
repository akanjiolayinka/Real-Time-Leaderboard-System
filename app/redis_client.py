from typing import AsyncIterator

from redis.asyncio import Redis

from .config import settings

redis: Redis | None = None


async def get_redis() -> AsyncIterator[Redis]:
    global redis
    if redis is None:
        redis = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_keepalive=True
        )
        # Test connection
        await redis.ping()
    try:
        yield redis
    finally:
        # Connection pool handles reuse; explicit close happens on shutdown.
        pass


async def close_redis() -> None:
    global redis
    if redis:
        await redis.aclose()
        redis = None
