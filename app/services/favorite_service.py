import asyncpg

from app.core.exceptions import NotFoundError
from app.repositories import favorite_repo


async def favorite_status(conn: asyncpg.Connection, product_id: int, user_id: int | None = None):
    status = await favorite_repo.count_favorites(conn, product_id, user_id)
    if not status:
        raise NotFoundError("Product not found.", "PRODUCT_NOT_FOUND")
    return dict(status)


async def set_favorite(conn: asyncpg.Connection, product_id: int, user_id: int, liked: bool):
    async with conn.transaction():
        await favorite_status(conn, product_id)
        if liked:
            await favorite_repo.add_favorite(conn, user_id, product_id)
        else:
            await favorite_repo.remove_favorite(conn, user_id, product_id)
        return await favorite_status(conn, product_id, user_id)
