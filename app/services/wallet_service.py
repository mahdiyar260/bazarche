
import asyncpg

from app.core.exceptions import AppException, NotFoundError, ConflictError
from app.schemas.wallet_schema import WalletTopUpRequest
from app.repositories import wallet_repo


async def get_balance(
        conn: asyncpg.Connection,
        user_id: int,
) -> dict:
    balance = await wallet_repo.get_wallet_balance(conn, user_id)
    if balance is None:
        raise NotFoundError(
            message="User not found",
            code="USER_NOT_FOUND",
        )
    return {"user_id": user_id, "wallet_balance": balance}

async def has_sufficient_wallet(
        conn: asyncpg.Connection,
        user_id: int,
        required_amount: int,
) -> bool:
    if required_amount < 0:
        raise AppException(
            message="Required amount must be non-negative",
            code="INVALID_AMOUNT",
            status_code=400
        )

    balance = await wallet_repo.get_wallet_balance(conn, user_id)
    if balance is None:
        raise NotFoundError(
            message="User not found",
            code="USER_NOT_FOUND",
        )
    return balance >= required_amount

async def top_up_wallet(
        conn: asyncpg.Connection,
        user_id: int,
        data: WalletTopUpRequest,
) -> dict:
    existing = await wallet_repo.get_transaction_by_idempotency_key(conn, data.idempotency_key)
    if existing:
        raise ConflictError(
            message="Transaction with this idempotency key already exists",
            code="DUPLICATE_TRANSACTION",
        )

    try:
        async with conn.transaction():
            new_balance = await wallet_repo.credit_wallet(
                conn=conn,
                user_id=user_id,
                amount=data.amount
            )
            if new_balance is None:
                raise NotFoundError(
                    message="User not found",
                    code="USER_NOT_FOUND",
                )

            tx = await wallet_repo.create_wallet_transaction(
                conn=conn,
                user_id=user_id,
                amount=data.amount,
                tx_type="topup",
                idempotency_key=data.idempotency_key,
            )

    except asyncpg.UniqueViolationError:
        raise ConflictError(
            message="Transaction with this idempotency key already exists",
            code="DUPLICATE_TRANSACTION",
        )

    return {
        "wallet_balance": new_balance,
        "transaction": dict(tx)
    }

async def deduct_balance(
        conn: asyncpg.Connection,
        user_id: int,
        amount: int,
        idempotency_key: str,
        order_id: int | None = None,
        tx_type: str = "purchase"
) -> dict:
    if amount <= 0:
        raise AppException(
            message="Deduct amount must be greater than zero",
            code="INVALID_AMOUNT",
            status_code=400
        )

    existing = await wallet_repo.get_transaction_by_idempotency_key(conn, idempotency_key)
    if existing:
        raise ConflictError(
            message="Transaction with this idempotency key already exists",
            code="DUPLICATE_TRANSACTION",
        )

    try:
        async with conn.transaction():
            current_balance = await wallet_repo.get_wallet_balance(
                conn, user_id, for_update=True
            )
            if current_balance is None:
                raise NotFoundError(
                    message="User not found",
                    code="USER_NOT_FOUND",
                )

            if current_balance < amount:
                raise AppException(
                    message="Insufficient wallet balance",
                    code="INSUFFICIENT_BALANCE",
                    status_code=400
                )

            new_balance = await wallet_repo.debit_wallet(conn, user_id, amount)
            assert new_balance is not None

            tx = await wallet_repo.create_wallet_transaction(
                conn=conn,
                user_id=user_id,
                order_id=order_id,
                amount=-amount,
                tx_type=tx_type,
                idempotency_key=idempotency_key,
            )

    except asyncpg.UniqueViolationError:
        raise ConflictError(
            message="Transaction with this idempotency key already exists",
            code="DUPLICATE_TRANSACTION",
        )

    return {
        "wallet_balance": new_balance,
        "transaction": dict(tx)
    }

async def list_my_transactions(
        conn: asyncpg.Connection,
        user_id: int,
        limit: int = 20,
        offset: int = 0
) -> list[dict]:
    rows = await wallet_repo.list_wallet_transactions(conn, user_id, limit, offset)
    return [dict(row) for row in rows]
