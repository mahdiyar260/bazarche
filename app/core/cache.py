
from collections.abc import Awaitable, Callable
from redis.exceptions import RedisError
from redis.asyncio import Redis
from functools import lru_cache
from pydantic import BaseModel
from typing import Any
import asyncio
import hashlib
import json
import uuid

from app.core.redis_client import get_redis_client


class CacheService:
    MISSING_SENTINEL = {"__cache_missing__": True}
    RELEASE_LOCK_SCRIPT = """
    if redis.call("GET", KEYS[1]) == ARGV[1] then
        return redis.call("DEL", KEYS[1])
    end
    return 0
    """

    def __init__(self) -> None:
        self.redis = get_redis_client()

    def get_client(self) -> Redis | None:
        return self.redis.get_client()

    @staticmethod
    def serialize(value: Any) -> str:
        if isinstance(value, BaseModel):
            return value.model_dump_json()
        if isinstance(value, list) and value and isinstance(value[0], BaseModel):
            return json.dumps(
                [item.model_dump(mode="json") for item in value],
                ensure_ascii=False,
            )
        return json.dumps(value, default=str, ensure_ascii=False)

    @staticmethod
    def build_list_key(namespace: str, version: int, params: dict[str, Any]) -> str:
        normalized: dict[str, Any] = {}
        for key, value in params.items():
            if value is None:
                continue
            if isinstance(value, str):
                cleaned = value.strip().lower()
                if not cleaned:
                    continue
                normalized[key] = cleaned
            else:
                normalized[key] = value

        raw = json.dumps(normalized, sort_keys=True, ensure_ascii=False, default=str)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
        return f"{namespace}:v{version}:{digest}"

    async def get_namespace_version(self, namespace: str) -> int:
        client = self.get_client()
        if client is None:
            return 0
        try:
            raw = await client.get(f"cache:ver:{namespace}")
            return int(raw) if raw is not None else 0
        except (RedisError, OSError, ValueError):
            return 0

    async def bump_namespace_version(self, namespace: str) -> None:
        client = self.get_client()
        if client is None:
            return
        try:
            await client.incr(f"cache:ver:{namespace}")
        except (RedisError, OSError):
            pass

    async def get_json(self, key: str) -> tuple[bool, Any]:
        client = self.get_client()
        if client is None:
            return False, None
        try:
            raw = await client.get(key)
            if raw is None:
                return False, None
            data = json.loads(raw)
            if isinstance(data, dict) and data.get("__cache_missing__") is True:
                return True, None
            return True, data
        except (RedisError, OSError, ValueError):
            return False, None

    async def set_json(self, key: str, value: Any, ttl: int) -> None:
        client = self.get_client()
        if client is None or ttl <= 0:
            return
        try:
            await client.set(key, self.serialize(value), ex=ttl)
        except (RedisError, OSError):
            pass

    async def delete_keys(self, *keys: str) -> None:
        client = self.get_client()
        if client is None or not keys:
            return
        try:
            await client.delete(*keys)
        except (RedisError, OSError):
            pass

    async def release_lock(self, lock_key: str, token: str) -> None:
        client = self.get_client()
        if client is None:
            return
        try:
            await client.eval(self.RELEASE_LOCK_SCRIPT, 1, lock_key, token)
        except (RedisError, OSError):
            pass

    async def get_or_load(
        self,
        key: str,
        ttl: int,
        loader: Callable[[], Awaitable[Any]],
        use_lock: bool = False,
        missing_ttl: int = 0,
        lock_ttl: int = 5,
        wait_retries: int = 10,
        wait_step: float = 0.05,
    ) -> Any:
        hit, cached = await self.get_json(key)
        if hit:
            return cached

        client = self.get_client()
        if not use_lock or client is None:
            value = await loader()
            if value is not None:
                await self.set_json(key, value, ttl)
            elif missing_ttl > 0:
                await self.set_json(key, self.MISSING_SENTINEL, missing_ttl)
            return value

        lock_key = f"lock:{key}"
        token = uuid.uuid4().hex
        try:
            acquired = bool(await client.set(lock_key, token, nx=True, ex=lock_ttl))
        except (RedisError, OSError):
            return await loader()

        if acquired:
            try:
                # Double-check after acquiring lock
                hit, cached = await self.get_json(key)
                if hit:
                    return cached
                value = await loader()
                if value is not None:
                    await self.set_json(key, value, ttl)
                elif missing_ttl > 0:
                    await self.set_json(key, self.MISSING_SENTINEL, missing_ttl)
                return value
            finally:
                await self.release_lock(lock_key, token)

        for _ in range(wait_retries):
            await asyncio.sleep(wait_step)
            hit, cached = await self.get_json(key)
            if hit:
                return cached

        # Fallback directly to DB
        return await loader()


@lru_cache
def get_cache() -> CacheService:
    return CacheService()
