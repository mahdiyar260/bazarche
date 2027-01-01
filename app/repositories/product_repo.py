
import asyncpg

SORT_CLAUSES: dict[str, str] = {
    "newest": "p.created_at DESC",
    "price_asc": "p.price ASC, p.created_at DESC",
    "price_desc": "p.price DESC, p.created_at DESC",
    "best_selling": "p.sales_count DESC, p.created_at DESC",
    "top_rated": "p.rating DESC, p.created_at DESC",
}


async def create_product(
        conn: asyncpg.Connection,
        vendor_id: int,
        title: str,
        description: str | None,
        price: int,
        stock: int,
) -> asyncpg.Record:
    query = """
        INSERT INTO products (vendor_id, title, description, price, stock)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING
            id, vendor_id, title, description, price, stock,
            rating, sales_count, is_active, created_at, updated_at;
    """
    row = await conn.fetchrow(query, vendor_id, title, description, price, stock)
    assert row is not None
    return row

async def get_product_by_id(
        conn: asyncpg.Connection,
        product_id: int
) -> asyncpg.Record | None:
    query = """
        SELECT
            p.id,
            p.vendor_id,
            p.title,
            p.description,
            p.price,
            p.stock,
            p.rating,
            p.sales_count,
            p.is_active,
            p.created_at,
            ARRAY(SELECT path FROM product_images WHERE product_id = p.id ORDER BY is_primary DESC, id) AS images,
            p.updated_at,
            v.owner_id,
            v.is_active as vendor_is_active
        FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE p.id = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, product_id)

async def list_products(
        conn: asyncpg.Connection,
        q: str | None = None,
        vendor_id: int | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
        in_stock: bool | None = None,
        sort_by: str = "newest",
        limit: int = 20,
        offset: int = 0,
) -> list[asyncpg.Record]:
    conditions = ["p.is_active = TRUE", "v.is_active = TRUE"]
    params: list[object] = []

    if q is not None and q.strip():
        params.append(f"%{q.strip()}%")
        conditions.append(f"p.title ILIKE ${len(params)}")

    if vendor_id is not None:
        params.append(vendor_id)
        conditions.append(f"p.vendor_id = ${len(params)}")

    if min_price is not None:
        params.append(min_price)
        conditions.append(f"p.price >= ${len(params)}")

    if max_price is not None:
        params.append(max_price)
        conditions.append(f"p.price <= ${len(params)}")

    if in_stock:
        conditions.append(f"p.stock > 0")
    elif in_stock is False:
        conditions.append(f"p.stock = 0")

    where_clause = " AND ".join(conditions)
    order_clause = SORT_CLAUSES.get(sort_by, SORT_CLAUSES["newest"])

    params.append(limit)
    limit_idx = len(params)
    params.append(offset)
    offset_idx = len(params)

    query = f"""
        SELECT
            p.id,
            p.vendor_id,
            p.title,
            p.description,
            p.price,
            p.stock,
            p.rating,
            p.sales_count,
            p.is_active,
            p.created_at,
            ARRAY(SELECT path FROM product_images WHERE product_id = p.id ORDER BY is_primary DESC, id) AS images,
            p.updated_at
        FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE {where_clause}
        ORDER BY {order_clause}
        LIMIT ${limit_idx} OFFSET ${offset_idx}           
    """
    return await conn.fetch(query, *params)

async def list_products_by_vendor(
        conn: asyncpg.Connection,
        vendor_id: int,
        limit: int = 20,
        offset: int = 0,
) -> list[asyncpg.Record]:
    query = """
        SELECT 
            id, vendor_id, title, description, price, stock,
            rating, sales_count, is_active, created_at, updated_at,
            ARRAY(SELECT path FROM product_images WHERE product_id = p.id ORDER BY is_primary DESC, id) AS images
        FROM products p
        WHERE vendor_id = $1
        ORDER BY created_at DESC
        LIMIT $2 OFFSET $3
    """
    return await conn.fetch(query, vendor_id, limit, offset)

async def update_product(
        conn: asyncpg.Connection,
        product_id: int,
        title: str | None,
        description: str | None,
        price: int | None,
        stock: int | None,
        is_active: bool | None
) -> asyncpg.Record | None:
    query = """
        Update products
        SET
            title = COALESCE($2, title),
            description = COALESCE($3, description),
            price = COALESCE($4, price),
            stock = COALESCE($5, stock),
            is_active = COALESCE($6, is_active),
            updated_at = NOW()
        WHERE id = $1
        RETURNING id, vendor_id, title, description, price, stock, rating, sales_count, is_active, created_at, updated_at,
            ARRAY(SELECT path FROM product_images WHERE product_id = products.id ORDER BY is_primary DESC, id) AS images;
    """
    return await conn.fetchrow(query, product_id, title, description, price, stock, is_active)

async def deactivate_product(
        conn: asyncpg.Connection,
        product_id: int
) -> asyncpg.Record | None:
    query = """
        UPDATE products
        SET is_active = FALSE, updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE
        RETURNING id, vendor_id, title, description, price, stock, rating, sales_count, is_active, created_at, updated_at
    """
    return await conn.fetchrow(query, product_id)

async def get_product_for_rating(
        conn: asyncpg.Connection,
        product_id: int
) -> asyncpg.Record | None:
    query = """
        SELECT
            p.id,
            p.is_active,
            v.owner_id,
            v.is_active AS vendor_is_active
        FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE p.id = $1
        LIMIT 1
        FOR UPDATE OF p
    """
    return await conn.fetchrow(query, product_id)

async def upsert_product_rating(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
        score: int
) -> asyncpg.Record:
    query = """
        INSERT INTO product_ratings (user_id, product_id, score)
        VALUES ($1, $2, $3)
        ON CONFLICT (user_id, product_id)
        DO UPDATE SET
            score = EXCLUDED.score,
            updated_at = NOW()
        RETURNING id, user_id, product_id, score, created_at, updated_at;
    """
    row = await conn.fetchrow(query, user_id, product_id, score)
    assert row is not None
    return row

async def recalculate_product_ratings(
        conn: asyncpg.Connection,
        product_id: int
) -> asyncpg.Record | None:
    query = """
        UPDATE products p
        SET
            rating = stats.avg_rating,
            updated_at = NOW()
        FROM (
            SELECT
                COALESCE(ROUND(AVG(score)::numeric, 1), 0.0) AS avg_rating,
                COUNT(*)::int AS rating_count
            FROM product_ratings
            WHERE product_id = $1
        ) AS stats
        WHERE p.id = $1
        RETURNING p.id AS product_id, p.rating, stats.rating_count, p.updated_at;
    """
    return await conn.fetchrow(query, product_id)


async def lock_gallery(conn: asyncpg.Connection, product_id: int):
    return await conn.fetchval("""
        SELECT v.owner_id FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE p.id = $1 FOR UPDATE OF p
    """, product_id)


async def list_images(conn: asyncpg.Connection, product_id: int) -> list[str]:
    rows = await conn.fetch("""
        SELECT path FROM product_images WHERE product_id = $1
        ORDER BY is_primary DESC, id
    """, product_id)
    return [row["path"] for row in rows]


async def add_image(conn: asyncpg.Connection, product_id: int, path: str, primary: bool):
    await conn.execute("""
        INSERT INTO product_images(product_id, path, is_primary) VALUES ($1, $2, $3)
    """, product_id, path, primary)


async def set_cover(conn: asyncpg.Connection, product_id: int, path: str):
    await conn.execute("UPDATE product_images SET is_primary = FALSE WHERE product_id = $1 AND is_primary", product_id)
    await conn.execute("UPDATE product_images SET is_primary = TRUE WHERE product_id = $1 AND path = $2", product_id, path)


async def delete_image(conn: asyncpg.Connection, product_id: int, path: str):
    await conn.execute("DELETE FROM product_images WHERE product_id = $1 AND path = $2", product_id, path)
