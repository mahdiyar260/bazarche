
import asyncpg

from app.core.exceptions import AppException, NotFoundError, PermissionDeniedError
from app.core.permissions import ensure_owner_or_admin
from app.repositories import product_repo, vendor_repo
from app.core.cache import get_cache
from app.db.session import db
from app.schemas.product_schema import (
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductRatingRequest
)

class ProductCachePolicy:
    LIST_NAMESPACE = "products:list"
    HOT_MAX_LIMIT = 50
    HOT_MAX_OFFSET = 40
    LIST_HOT_TTL = 60
    LIST_FILTER_TTL = 45
    LIST_SEARCH_TTL = 30
    DETAIL_TTL = 120
    MISSING_TTL = 15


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
    result = dict(product)

    cache = get_cache()
    await cache.delete_keys(f"product:detail:{result['id']}")
    await cache.bump_namespace_version(ProductCachePolicy.LIST_NAMESPACE)

    return result

async def list_public_products(
        # without conn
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

    async def load_from_db() -> list[dict]:
        async with db.get_pool().acquire() as conn:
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

    if limit > ProductCachePolicy.HOT_MAX_LIMIT or offset > ProductCachePolicy.HOT_MAX_OFFSET:
        return await load_from_db()
    cache = get_cache()
    version = await cache.get_namespace_version(ProductCachePolicy.LIST_NAMESPACE)
    key = cache.build_list_key(
        ProductCachePolicy.LIST_NAMESPACE,
        version,
        {
            "q": q,
            "vendor_id": vendor_id,
            "min_price": min_price,
            "max_price": max_price,
            "in_stock": in_stock,
            "sort_by": sort_by,
            "limit": limit,
            "offset": offset,
        },
    )

    if q and q.strip():
        ttl = ProductCachePolicy.LIST_SEARCH_TTL
    elif (
            vendor_id is not None
            or min_price is not None
            or max_price is not None
            or in_stock is not None
    ):
        ttl = ProductCachePolicy.LIST_FILTER_TTL
    else:
        ttl = ProductCachePolicy.LIST_HOT_TTL

    return await cache.get_or_load(
        key=key,
        ttl=ttl,
        loader=load_from_db,
        use_lock=(offset == 0),
    )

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
        # without conn,
        product_id: int
) -> dict:
    async def load_from_db() -> dict | None:
        async with db.get_pool().acquire() as conn:
            product = await product_repo.get_product_by_id(conn, product_id)
            if not product or not product["is_active"] or not product["vendor_is_active"]:
                return None
            return dict(product)

    product = await get_cache().get_or_load(
        key=f"product:detail:{product_id}",
        ttl=ProductCachePolicy.DETAIL_TTL,
        loader=load_from_db,
        use_lock=True,
        missing_ttl=ProductCachePolicy.MISSING_TTL,
    )
    if product is None:
        raise NotFoundError(
            message="Product not found.",
            code="PRODUCT_NOT_FOUND",
        )

    return product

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
    result = dict(updated)

    cache = get_cache()
    await cache.delete_keys(f"product:detail:{product_id}")
    await cache.bump_namespace_version(ProductCachePolicy.LIST_NAMESPACE)
    return result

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
    result = dict(deactivated)

    cache = get_cache()
    await cache.delete_keys(f"product:detail:{product_id}")
    await cache.bump_namespace_version(ProductCachePolicy.LIST_NAMESPACE)
    return result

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
        result = {
            "product_id": product_id,
            "score": rating_row["score"],
            "rating": stats_row["rating"],
            "rating_count": stats_row["rating_count"],
            "updated_at": rating_row["updated_at"],
        }

    await get_cache().delete_keys(f"product:detail:{product_id}")
    return result
