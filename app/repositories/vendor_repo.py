
import asyncpg

async def get_vendor_by_owner_id(
        conn: asyncpg.Connection,
        owner_id: int
) -> asyncpg.Record | None:
    query = """
        SELECT id, owner_id, title, slug, description, is_active, created_at, updated_at
        FROM vendors
        WHERE owner_id = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, owner_id)

async def get_vendor_by_slug(
        conn: asyncpg.Connection,
        slug: str
) -> asyncpg.Record | None:
    query = """
        SELECT id, owner_id, title, slug, description, is_active, created_at, updated_at
        FROM vendors
        WHERE slug = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, slug)

async def get_vendor_by_id(
        conn: asyncpg.Connection,
        vendor_id: int
) -> asyncpg.Record | None:
    query = """
        SELECT id, owner_id, title, slug, description, is_active, created_at, updated_at
        FROM vendors
        WHERE id = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, vendor_id)

async def list_vendors(
        conn: asyncpg.Connection,
        q: str | None = None,
        limit: int = 20,
        offset: int = 0
) -> list[asyncpg.Record]:
    conditions = ["is_active = TRUE"]
    params: list[object] = []

    if q is not None and q.strip():
        params.append(f"%{q.strip()}%")
        conditions.append(f"title ILIKE ${len(params)}")

    where_clause = " AND ".join(conditions)
    params.append(limit)
    limit_idx = len(params)
    params.append(offset)
    offset_idx = len(params)

    query = f"""
        SELECT id, owner_id, title, slug, description, is_active, created_at, updated_at
        FROM vendors
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT ${limit_idx} OFFSET ${offset_idx}
    """
    return await conn.fetch(query, *params)

async def create_vendor(
        conn: asyncpg.Connection,
        owner_id: int,
        title: str,
        slug: str,
        description: str | None
) -> asyncpg.Record:
    query = """
        INSERT INTO vendors (owner_id, title, slug, description)
        VALUES ($1, $2, $3, $4)
        RETURNING id, owner_id, title, slug, description, is_active, created_at, updated_at
    """
    row = await conn.fetchrow(query, owner_id, title, slug, description)
    assert row is not None
    return row

async def update_vendor(
        conn: asyncpg.Connection,
        vendor_id: int,
        title: str | None,
        description: str | None,
        is_active: bool | None
) -> asyncpg.Record | None:
    query = """
        UPDATE vendors
        SET
            title = COALESCE($2, title),
            description = COALESCE($3, description),
            is_active = COALESCE($4, is_active),
            updated_at = NOW()
        WHERE id = $1
        RETURNING id, owner_id, title, slug, description, is_active, created_at, updated_at
    """
    return await conn.fetchrow(query, vendor_id, title, description, is_active)

async def deactivate_vendor(
        conn: asyncpg.Connection,
        vendor_id: int
) -> asyncpg.Record | None:
    query = """
        UPDATE vendors
        SET is_active = FALSE, updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE
        RETURNING id, owner_id, title, slug, description, is_active, created_at, updated_at 
    """
    return await conn.fetchrow(query, vendor_id)


async def get_vendor_by_product_id(conn: asyncpg.Connection, product_id: int):
    query = """
        SELECT v.id, v.title, v.slug, v.description, v.is_active, v.created_at, v.updated_at
        FROM products p
        INNER JOIN vendors v ON v.id = p.vendor_id
        WHERE p.id = $1 AND p.is_active AND v.is_active
    """
    return await conn.fetchrow(query, product_id)
