
import asyncpg


async def upsert_cart_item(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
        quantity: int,
) -> asyncpg.Record:
    query = """
        INSERT INTO cart_items (user_id, product_id, quantity)
        VALUES ($1, $2, $3)
        ON CONFLICT (user_id, product_id)
        DO UPDATE SET quantity = cart_items.quantity + EXCLUDED.quantity
        RETURNING id, user_id, product_id, quantity, created_at
    """
    row = await conn.fetchrow(query, user_id, product_id, quantity)
    assert row is not None
    return row

async def get_cart_item(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
) -> asyncpg.Record | None:
    query = """
        SELECT id, user_id, product_id, quantity, created_at
        FROM cart_items
        WHERE user_id = $1 AND product_id = $2
        LIMIT 1
    """
    return await conn.fetchrow(query, user_id, product_id)

async def list_cart_items(
        conn: asyncpg.Connection,
        user_id: int,
) -> list[asyncpg.Record]:
    query = """
        SELECT
            ci.id,
            ci.product_id,
            p.vendor_id,
            p.title,
            p.price as unit_price,
            ci.quantity,
            p.stock,
            (ci.quantity * p.price) AS subtotal,
            (p.is_active AND v.is_active AND p.stock >= ci.quantity) as is_available,
            ci.created_at
        FROM cart_items ci
        INNER JOIN products p ON p.id = ci.product_id
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE ci.user_id = $1
        ORDER BY ci.created_at DESC
    """
    return await conn.fetch(query, user_id)

async def update_cart_item_quantity(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
        quantity: int,
) -> asyncpg.Record | None:
    query = """
        UPDATE cart_items
        SET quantity = $3
        WHERE user_id = $1 AND product_id = $2
        RETURNING id, user_id, product_id, quantity, created_at
    """
    return await conn.fetchrow(query, user_id, product_id, quantity)

async def delete_cart_item(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
) -> asyncpg.Record | None:
    query = """
        DELETE FROM cart_items
        WHERE user_id = $1 AND product_id = $2
        RETURNING id, user_id, product_id, quantity, created_at
    """
    return await conn.fetchrow(query, user_id, product_id)

async def clear_cart(
        conn: asyncpg.Connection,
        user_id: int,
) -> int:
    query = """
        DELETE FROM cart_items
        WHERE user_id = $1
        RETURNING id
    """
    rows = await conn.fetch(query, user_id)
    return len(rows)
