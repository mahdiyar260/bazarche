
from app.core.config import get_settings
from redis.asyncio import Redis
from functools import lru_cache


class RedisClient:
    def __init__(self) -> None:
        self.client: Redis | None = None

    async def connect(self) -> None:
        settings = get_settings()
        self.client = Redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
            retry_on_timeout=False,
            health_check_interval=30,
        )
        try:
            await self.client.ping()
        except Exception:
            pass

    async def disconnect(self) -> None:
        if self.client is not None:
            await self.client.aclose()
            self.client = None

    def get_client(self) -> Redis | None:
        return self.client

@lru_cache
def get_redis_client() -> RedisClient:
    return RedisClient()
