import asyncio
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import PermissionDeniedError
from app.core.permissions import ensure_admin, ensure_owner_or_admin


def test_permissions():
    ensure_admin({"role": "admin"})
    ensure_owner_or_admin({"id": 1}, 1)
    ensure_owner_or_admin({"role": "admin"}, 1)
    with pytest.raises(PermissionDeniedError):
        ensure_admin({"role": "user"})
    with pytest.raises(PermissionDeniedError):
        ensure_owner_or_admin({"id": 2}, 1)


def test_security(client):
    from app.core.security import (
        create_access_token,
        decode_access_token,
        hash_password,
        verify_password,
    )
    from app.db.session import Database

    hashed = hash_password("test value")
    assert verify_password("test value", hashed)
    assert not verify_password("something else", hashed)
    assert decode_access_token(create_access_token(7, {"role": "user"}))["sub"] == "7"
    with pytest.raises(RuntimeError):
        Database().get_pool()


def test_migrations(client):
    from app.db.migrations import run_migrations
    from app.db.session import db
    from app.core.config import get_settings

    client.portal.call(run_migrations)

    async def versions():
        return await db.get_pool().fetchval("SELECT count(*) FROM schema_migrations")

    assert client.portal.call(versions) == len(
        list(get_settings().MIGRATIONS_DIR.glob("*.sql"))
    )


def test_redis(client, monkeypatch, api):
    from app.core.cache import get_cache
    from app.core.redis_client import get_redis_client
    from app.core.config import get_settings

    assert get_settings().redis_url.startswith("redis://")
    assert client.get("/health").json()["redis"] == "ok"
    cache = get_cache()

    async def check():
        loader = AsyncMock(return_value={"id": 1})
        assert await cache.get_or_load("test", 10, loader, use_lock=True) == {"id": 1}
        assert await cache.get_or_load("test", 10, loader, use_lock=True) == {"id": 1}
        loader.assert_awaited_once()
        await cache.delete_keys("test")
        assert await cache.get_json("test") == (False, None)

        async def load():
            await asyncio.sleep(0.04)
            return "value"

        slow = AsyncMock(side_effect=load)
        assert (
            await asyncio.gather(
                *(
                    cache.get_or_load("parallel", 10, slow, use_lock=True)
                    for _ in range(5)
                )
            )
            == ["value"] * 5
        )
        slow.assert_awaited_once()

    client.portal.call(check)
    unavailable = AsyncMock()
    unavailable.ping.side_effect = OSError()
    unavailable.get.side_effect = OSError()
    unavailable.set.side_effect = OSError()
    monkeypatch.setattr(get_redis_client(), "client", unavailable)
    assert client.get("/health").json()["redis"] == "down"
    assert isinstance(api("GET", "products"), list)
