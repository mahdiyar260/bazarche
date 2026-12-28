
import asyncpg

from app.core.exceptions import AppException, ConflictError, NotFoundError
from app.repositories import order_repo, cart_repo, wallet_repo
from app.schemas.order_schema import OrderCheckoutRequest
from app.core.permissions import ensure_owner_or_admin
from app.core.cache import get_cache


#The most professional function in this project!
#This function works on all 6 entities and all database tables.
async def checkout(
        conn: asyncpg.Connection,
        user_id: int,
        data: OrderCheckoutRequest
) -> dict:
    existing = await order_repo.get_order_by_idempotency_key(conn, data.idempotency_key)
    if existing:
        raise ConflictError(
            message="Order with this idempotency key already exists.",
            code="DUPLICATE_ORDER",
        )
    try:
        async with conn.transaction():
            current_balance = await wallet_repo.get_wallet_balance(
                conn, user_id, for_update=True
            )
            if current_balance is None:
                raise NotFoundError(
                    message="User not found.",
                    code="USER_NOT_FOUND",
                )

            cart_items = await order_repo.get_cart_items_for_checkout(conn, user_id)
            if not cart_items:
                raise AppException(
                    message="Your cart is empty.",
                    code="EMPTY_CART",
                    status_code=400
                )

            total_amount = 0
            for item in cart_items:
                if not item["is_active"] or not item["vendor_is_active"]:
                    raise AppException(
                        message=f"Product {item['title']} is no longer available.",
                        code="PRODUCT_UNAVAILABLE",
                        status_code=400
                    )
                if item["quantity"] > item["stock"]:
                    raise AppException(
                        message=f"Insufficient stock for product '{item['title']}'.",
                        code="INSUFFICIENT_STOCK",
                        status_code=400
                    )
                total_amount += item["quantity"] * item["price"]
            if current_balance < total_amount:
                raise AppException(
                    message="Insufficient wallet balance.",
                    code="INSUFFICIENT_BALANCE",
                    status_code=400
                )
            order = await order_repo.create_order(
                conn=conn,
                user_id=user_id,
                total_amount=total_amount,
                status="paid",
                idempotency_key=data.idempotency_key
            )

            created_items: list[dict] = []
            for item in cart_items:
                updated_product_id = await order_repo.decrement_product_stock(
                    conn=conn,
                    product_id=item["product_id"],
                    quantity=item["quantity"],
                )
                assert updated_product_id is not None

                order_item = await order_repo.create_order_item(
                    conn=conn,
                    order_id=order["id"],
                    product_id=item["product_id"],
                    vendor_id=item["vendor_id"],
                    quantity=item["quantity"],
                    unit_price=item["price"],
                )
                created_items.append({
                    **dict(order_item),
                    "title": item["title"],
                    "subtotal": item["quantity"] * item["price"],
                })

            if total_amount > 0:
                new_balance = await wallet_repo.debit_wallet(conn, user_id, total_amount)
                assert new_balance is not None

                await wallet_repo.create_wallet_transaction(
                    conn=conn,
                    user_id=user_id,
                    order_id=order["id"],
                    amount=-total_amount,
                    tx_type="purchase",
                    idempotency_key=f"order:{data.idempotency_key}",
                )

            await cart_repo.clear_cart(conn, user_id)

    except asyncpg.UniqueViolationError:
        raise ConflictError(
            message="Order with this idempotency key already exists.",
            code="DUPLICATE_ORDER",
        )

    keys = {f"product:detail:{item['product_id']}" for item in cart_items}
    await get_cache().delete_keys(*keys)

    return {
        **dict(order),
        "items": created_items
    }

async def list_my_orders(
        conn: asyncpg.Connection,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
) -> list[dict]:
    rows = await order_repo.list_orders_by_user(conn, user_id, limit, offset)
    return [dict(row) for row in rows]

async def get_order_detail(
        conn: asyncpg.Connection,
        order_id: int,
        current_user: dict
) -> dict:
    order = await order_repo.get_order_by_id(conn, order_id)
    if not order:
        raise NotFoundError(
            message="Order not found.",
            code="ORDER_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=order["user_id"],
        message="You don't have permission to view this order.",
        code="ORDER_PERMISSION_DENIED",
    )

    items = await order_repo.list_order_items(conn, order_id)
    return {
        **dict(order),
        "items": [dict(item) for item in items]
    }
