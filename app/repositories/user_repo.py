
import asyncpg


async def get_user_by_username_or_email(
        conn: asyncpg.Connection,
        username: str,
        email: str
) -> asyncpg.Record | None:
    query = """
        SELECT id, username, email
        FROM users
        WHERE username = $1 OR email = $2
        LIMIT 1
    """
    return await conn.fetchrow(query, username, email)

async def get_user_by_username(
        conn: asyncpg.Connection,
        username: str
) -> asyncpg.Record | None:
    query = """
        SELECT id, username, email, password_hash, city, wallet_balance, role, is_active, created_at, updated_at
        FROM users
        WHERE username = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, username)

async def get_user_by_id(
        conn: asyncpg.Connection,
        user_id: int
) -> asyncpg.Record | None:
    query = """
        SELECT id, username, email, password_hash, city, wallet_balance, role, is_active, created_at, updated_at
        FROM users
        WHERE id = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, user_id)

async def create_user(
        conn: asyncpg.Connection,
        username: str,
        email: str,
        password_hash: str,
        city: str | None
) -> asyncpg.Record:
    query = """
        INSERT INTO users (username, email, password_hash, city)
        VALUES ($1, $2, $3, $4)
        RETURNING id, username, email, city, wallet_balance, role, is_active, created_at, updated_at
    """
    row = await conn.fetchrow(query, username, email, password_hash, city)
    assert row is not None
    return row

async def update_user(
        conn: asyncpg.Connection,
        user_id: int,
        username: str | None,
        email: str | None,
        city: str | None,
) -> asyncpg.Record | None:
    query = """
        UPDATE users
        SET
            username = COALESCE($2, username),
            email = COALESCE($3, email),
            city = COALESCE($4, city),
            updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE
        RETURNING id, username, email, city, wallet_balance, role, is_active, created_at, updated_at
    """
    return await conn.fetchrow(query, user_id, username, email, city)

async def deactivate_user(
        conn: asyncpg.Connection,
        user_id: int
) -> asyncpg.Record | None:
    query = """
        UPDATE users
        SET is_active = FALSE, updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE
        RETURNING id, username, email, city, wallet_balance, role, is_active, created_at, updated_at    
    """
    return await conn.fetchrow(query, user_id)
