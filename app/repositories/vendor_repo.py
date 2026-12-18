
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
        limit: int = 20,
        offset: int = 0
) -> list[asyncpg.Record]:
    query = """
        SELECT id, owner_id, title, slug, description, is_active, created_at, updated_at
        FROM vendors
        WHERE is_active = TRUE
        ORDER BY created_at DESC
        LIMIT $1 OFFSET $2
    """
    return await conn.fetch(query, limit, offset)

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
