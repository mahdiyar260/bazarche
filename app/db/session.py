
from asyncpg.pool import Pool
import asyncpg

from app.core.config import get_settings


class Database:
    def __init__(self) -> None:
        self.pool: Pool | None = None

    async def connect(self) -> None:
        settings = get_settings()
        self.pool = await asyncpg.create_pool(
            dsn=settings.postgres_dsn,
            min_size=settings.POSTGRES_POOL_MIN_SIZE,
            max_size=settings.POSTGRES_POOL_MAX_SIZE,
        )

    async def disconnect(self) -> None:
        if self.pool is not None:
            await self.pool.close()

    def get_pool(self) -> Pool:
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized")
        return self.pool

db = Database()
