
import asyncpg


async def get_order_by_idempotency_key(
        conn: asyncpg.Connection,
        idempotency_key: str,
) -> asyncpg.Record | None:
    query = """
        SELECT id, user_id, total_amount, status, idempotency_key, created_at
        FROM orders
        WHERE idempotency_key = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, idempotency_key)

async def get_cart_items_for_checkout(
        conn: asyncpg.Connection,
        user_id: int,
) -> list[asyncpg.Record]:
    query = """
        SELECT
            ci.product_id,
            ci.quantity,
            p.vendor_id,
            p.title,
            p.price,
            p.stock,
            p.is_active,
            v.is_active AS vendor_is_active
        FROM cart_items ci
        INNER JOIN products p ON p.id = ci.product_id
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE ci.user_id = $1
        ORDER BY p.id ASC
        FOR UPDATE OF p
    """
    return await conn.fetch(query, user_id)

async def decrement_product_stock(
        conn: asyncpg.Connection,
        product_id: int,
        quantity: int,
) -> int | None:
    query = """
        UPDATE products
        SET
            stock = stock - $2,
            sales_count = sales_count + $2,
            updated_at = NOW()
        WHERE id = $1 AND stock >= $2
        RETURNING id
    """
    return await conn.fetchval(query, product_id, quantity)

async def create_order(
        conn: asyncpg.Connection,
        user_id: int,
        total_amount: int,
        status: str,
        idempotency_key: str,
) -> asyncpg.Record:
    query = """
        INSERT INTO orders (user_id, total_amount, status, idempotency_key)
        VALUES ($1, $2, $3, $4)
        RETURNING id, user_id, total_amount, status, idempotency_key, created_at
    """
    row = await conn.fetchrow(query, user_id, total_amount, status, idempotency_key)
    assert row is not None
    return row

async def create_order_item(
        conn: asyncpg.Connection,
        order_id: int,
        product_id: int,
        vendor_id: int,
        quantity: int,
        unit_price: int,
) -> asyncpg.Record:
    query = """
        INSERT INTO order_items (order_id, product_id, vendor_id, quantity, unit_price)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id, order_id, product_id, vendor_id, quantity, unit_price
    """
    row = await conn.fetchrow(query, order_id, product_id, vendor_id, quantity, unit_price)
    assert row is not None
    return row

async def list_orders_by_user(
        conn: asyncpg.Connection,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
) -> list[asyncpg.Record]:
    query = """
        SELECT id, user_id, total_amount, status, idempotency_key, created_at
        FROM orders
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2 OFFSET $3
    """
    return await conn.fetch(query, user_id, limit, offset)

async def get_order_by_id(
        conn: asyncpg.Connection,
        order_id: int,
) -> asyncpg.Record | None:
    query = """
        SELECT id, user_id, total_amount, status, idempotency_key, created_at
        FROM orders
        WHERE id = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, order_id)

async def list_order_items(
        conn: asyncpg.Connection,
        order_id: int
) -> list[asyncpg.Record]:
    query = """
        SELECT
            oi.id,
            oi.order_id,
            oi.product_id,
            oi.vendor_id,
            p.title,
            oi.quantity,
            oi.unit_price,
            (oi.quantity * oi.unit_price) AS subtotal
        FROM order_items oi
        INNER JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = $1
        ORDER BY oi.id ASC
    """
    return await conn.fetch(query, order_id)
