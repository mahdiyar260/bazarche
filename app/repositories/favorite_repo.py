import asyncpg


async def list_favorites(conn: asyncpg.Connection, user_id: int, limit: int, offset: int):
    return await conn.fetch("""
        SELECT p.*, ARRAY(SELECT path FROM product_images WHERE product_id = p.id
                           ORDER BY is_primary DESC, id) AS images
        FROM favorites f
        INNER JOIN products p ON p.id = f.product_id
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE f.user_id = $1 AND p.is_active AND v.is_active
        ORDER BY f.created_at DESC, p.id DESC LIMIT $2 OFFSET $3
    """, user_id, limit, offset)


async def add_favorite(conn: asyncpg.Connection, user_id: int, product_id: int):
    await conn.execute("""
        INSERT INTO favorites(user_id, product_id) VALUES ($1, $2)
        ON CONFLICT DO NOTHING
    """, user_id, product_id)


async def remove_favorite(conn: asyncpg.Connection, user_id: int, product_id: int):
    await conn.execute("DELETE FROM favorites WHERE user_id = $1 AND product_id = $2", user_id, product_id)


async def count_favorites(conn: asyncpg.Connection, product_id: int, user_id: int | None):
    return await conn.fetchrow("""
        SELECT count(f.user_id) AS likes, coalesce(bool_or(f.user_id = $2), false) AS liked
        FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        LEFT JOIN favorites f ON f.product_id = p.id
        WHERE p.id = $1 AND p.is_active AND v.is_active
        GROUP BY p.id
    """, product_id, user_id)
