
import asyncpg


async def get_wallet_balance(
        conn: asyncpg.Connection,
        user_id: int,
        for_update: bool = False,
) -> int | None:
    lock_clause = " FOR UPDATE" if for_update else ""
    query = f"""
        SELECT wallet_balance
        FROM users
        WHERE id = $1 AND is_active = TRUE
        LIMIT 1{lock_clause}
    """
    return await conn.fetchval(query, user_id)

async def credit_wallet(
        conn: asyncpg.Connection,
        user_id: int,
        amount: int
) -> int | None:
    query = """
        UPDATE users
        SET wallet_balance = wallet_balance + $2, updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE
        RETURNING wallet_balance
    """
    return await conn.fetchval(query, user_id, amount)

async def debit_wallet(
        conn: asyncpg.Connection,
        user_id: int,
        amount: int
) -> int | None:
    query = """
        UPDATE users
        SET wallet_balance = wallet_balance - $2, updated_at = NOW()
        WHERE id = $1 AND is_active = TRUE AND wallet_balance >= $2
        RETURNING wallet_balance
    """
    return await conn.fetchval(query, user_id, amount)

async def create_wallet_transaction(
        conn: asyncpg.Connection,
        user_id: int,
        amount: int,
        tx_type: str,
        idempotency_key: str,
        order_id: int | None = None
) -> asyncpg.Record:
    query = """
        INSERT INTO wallet_transactions (user_id, order_id, amount, tx_type, idempotency_key)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id, user_id, order_id, amount, tx_type, idempotency_key, created_at
    """
    row = await conn.fetchrow(query, user_id, order_id, amount, tx_type, idempotency_key)
    assert row is not None
    return row

async def get_transaction_by_idempotency_key(
        conn: asyncpg.Connection,
        idempotency_key: str,
) -> asyncpg.Record | None:
    query = """
        SELECT id, user_id, order_id, amount, tx_type, idempotency_key, created_at
        FROM wallet_transactions
        WHERE idempotency_key = $1
        LIMIT 1
    """
    return await conn.fetchrow(query, idempotency_key)

async def list_wallet_transactions(
        conn: asyncpg.Connection,
        user_id: int,
        limit: int = 20,
        offset: int = 0
) -> list[asyncpg.Record]:
    query = """
        SELECT id, user_id, order_id, amount, tx_type, idempotency_key, created_at
        FROM wallet_transactions
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2 OFFSET $3
    """
    return await conn.fetch(query, user_id, limit, offset)
