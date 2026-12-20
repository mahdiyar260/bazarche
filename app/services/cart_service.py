
import asyncpg

from app.core.exceptions import AppException, NotFoundError
from app.repositories import cart_repo, product_repo
from app.schemas.cart_schema import (
    CartItemAddRequest,
    CartItemUpdateRequest
)


async def add_to_cart(
        conn: asyncpg.Connection,
        user_id: int,
        data: CartItemAddRequest
) -> dict:
    product = await product_repo.get_product_by_id(conn, data.product_id)
    if not product or not product["is_active"] or not product["vendor_is_active"]:
        raise NotFoundError(
            message=f"Product not found.",
            code="PRODUCT_NOT_FOUND",
        )

    existing = await cart_repo.get_cart_item(conn, user_id, data.product_id)
    new_quantity = (existing["quantity"] if existing else 0) + data.quantity

    if new_quantity > product["stock"]:
        raise AppException(
            message="Requested quantity exceeds available stock.",
            code="INSUFFICIENT_STOCK",
            status_code=400,
        )

    item = await cart_repo.upsert_cart_item(
        conn=conn,
        user_id=user_id,
        product_id=data.product_id,
        quantity=data.quantity,
    )
    return dict(item)

async def get_my_cart(
        conn: asyncpg.Connection,
        user_id: int
) -> dict:
    rows = await cart_repo.list_cart_items(conn, user_id)
    items = [dict(row) for row in rows]
    total_items = sum(item["quantity"] for item in items)
    total_amount = sum(item["subtotal"] for item in items)

    return {
        "items": items,
        "total_items": total_items,
        "total_amount": total_amount,
    }

async def update_cart_item(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int,
        data: CartItemUpdateRequest
) -> dict:
    existing = await cart_repo.get_cart_item(conn, user_id, product_id)
    if not existing:
        raise NotFoundError(
            message=f"Cart item not found.",
            code="CART_ITEM_NOT_FOUND",
        )

    product = await product_repo.get_product_by_id(conn, product_id)
    if not product or not product["is_active"] or not product["vendor_is_active"]:
        raise NotFoundError(
            message=f"Product not found.",
            code="PRODUCT_NOT_FOUND",
        )

    if data.quantity > product["stock"]:
        raise AppException(
            message="Requested quantity exceeds available stock.",
            code="INSUFFICIENT_STOCK",
            status_code=400,
        )

    updated = await cart_repo.update_cart_item_quantity(
        conn=conn,
        user_id=user_id,
        product_id=product_id,
        quantity=data.quantity,
    )
    assert updated is not None
    return dict(updated)

async def remove_cart_item(
        conn: asyncpg.Connection,
        user_id: int,
        product_id: int
) -> dict:
    deleted = await cart_repo.delete_cart_item(conn, user_id, product_id)
    if not deleted:
        raise NotFoundError(
            message=f"Cart item not found.",
            code="CART_ITEM_NOT_FOUND",
        )
    return dict(deleted)

async def clear_my_cart(
        conn: asyncpg.Connection,
        user_id: int
) -> dict:
    cleared_items = await cart_repo.clear_cart(conn, user_id)
    return {"cleared_items": cleared_items}

