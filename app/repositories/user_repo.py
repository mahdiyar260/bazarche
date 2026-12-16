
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
        SELECT id, username, email, password_hash, city, wallet_balance, created_at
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
    SELECT id, username, email, password_hash, city, wallet_balance, created_at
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
        RETURNING id, username, email, city, wallet_balance, created_at
    """
    row = await conn.fetchrow(query, username, email, password_hash, city)
    assert row is not None
    return row
