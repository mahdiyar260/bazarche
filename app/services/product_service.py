
import asyncpg

from app.core.exceptions import AppException, NotFoundError, PermissionDeniedError
from app.core.permissions import ensure_owner_or_admin
from app.repositories import product_repo, vendor_repo
from app.schemas.product_schema import (
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductRatingRequest
)


async def create_product(
        conn: asyncpg.Connection,
        owner_id: int,
        data: ProductCreateRequest,
) -> dict:
    vendor = await vendor_repo.get_vendor_by_owner_id(conn, owner_id)
    if not vendor:
        raise NotFoundError(
            message="You must create a vendor store before adding products.",
            code="VENDOR_NOT_FOUND",
        )

    if not vendor["is_active"]:
        raise PermissionDeniedError(
            message="Cannot add product to an inactive vendor store.",
            code="VENDOR_INACTIVE"
        )

    product = await product_repo.create_product(
        conn=conn,
        vendor_id=vendor["id"],
        title=data.title,
        description=data.description,
        price=data.price,
        stock=data.stock,
    )
    return dict(product)

async def list_public_products(
        conn: asyncpg.Connection,
        q: str | None = None,
        vendor_id: int | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
        in_stock: bool | None = None,
        sort_by: str = "newest",
        limit: int = 20,
        offset: int = 0
) -> list[dict]:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise AppException(
            message="Min_price cannot be greater than max_price.",
            code="INVALID_PRICE_RANGE",
            status_code=400
        )

    rows = await product_repo.list_products(
        conn=conn,
        q=q,
        vendor_id=vendor_id,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort_by=sort_by,
        limit=limit,
        offset=offset
    )
    return [dict(row) for row in rows]

async def list_my_products(
        conn: asyncpg.Connection,
        owner_id: int,
        limit: int = 20,
        offset: int = 0
) -> list[dict]:
    vendor = await vendor_repo.get_vendor_by_owner_id(conn, owner_id)
    if not vendor:
        raise NotFoundError(
            message="Vendor store not found.",
            code="VENDOR_NOT_FOUND",
        )

    rows = await product_repo.list_products_by_vendor(
        conn=conn,
        vendor_id=vendor["id"],
        limit=limit,
        offset=offset
    )
    return [dict(row) for row in rows]

async def get_public_product_by_id(
        conn: asyncpg.Connection,
        product_id: int
) -> dict:
    product = await product_repo.get_product_by_id(conn, product_id)
    if not product or not product["is_active"] or not product["vendor_is_active"]:
        raise NotFoundError(
            message="Product not found.",
            code="PRODUCT_NOT_FOUND",
        )
    return dict(product)

async def update_product(
        conn: asyncpg.Connection,
        product_id: int,
        current_user: dict,
        data: ProductUpdateRequest
) -> dict:
    product = await product_repo.get_product_by_id(conn, product_id)
    if not product:
        raise NotFoundError(
            message="Product not found.",
            code="PRODUCT_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=product["owner_id"],
        message="You don't have permission to update this product.",
        code="PRODUCT_PERMISSION_DENIED",
    )

    updated = await product_repo.update_product(
        conn=conn,
        product_id=product_id,
        title=data.title,
        description=data.description,
        price=data.price,
        stock=data.stock,
        is_active=data.is_active,
    )
    assert updated is not None
    return dict(updated)

async def delete_product(
        conn: asyncpg.Connection,
        product_id: int,
        current_user: dict,
) -> dict:
    product = await product_repo.get_product_by_id(conn, product_id)
    if not product or not product["is_active"]:
        raise NotFoundError(
            message="Product not found.",
            code="PRODUCT_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=product["owner_id"],
        message="You don't have permission to delete this product.",
        code="PRODUCT_PERMISSION_DENIED",
    )

    deactivated = await product_repo.deactivate_product(conn, product_id)
    assert deactivated is not None
    return dict(deactivated)

async def rate_product(
        conn: asyncpg.Connection,
        product_id: int,
        user_id: int,
        data: ProductRatingRequest
) -> dict:
    async with conn.transaction():
        product = await product_repo.get_product_for_rating(conn, product_id)
        if not product or not product["is_active"] or not product["vendor_is_active"]:
            raise NotFoundError(
                message="Product not found.",
                code="PRODUCT_NOT_FOUND",
            )

        if product["owner_id"] == user_id:
            raise PermissionDeniedError(
                message="You cannot rate your own product.",
                code="SELF_RATING_NOT_ALLOWED",
            )

        rating_row = await product_repo.upsert_product_rating(
            conn=conn,
            user_id=user_id,
            product_id=product_id,
            score=data.score,
        )
        stats_row = await product_repo.recalculate_product_ratings(conn, product_id)
        assert stats_row is not None
        return {
            "product_id": product_id,
            "score": rating_row["score"],
            "rating": stats_row["rating"],
            "rating_count": stats_row["rating_count"],
            "updated_at": rating_row["updated_at"],
        }
