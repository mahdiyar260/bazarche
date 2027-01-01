import asyncio

import asyncpg

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.schemas.vendor_schema import VendorCreateRequest, VendorUpdateRequest
from app.core.permissions import ensure_owner_or_admin
from app.repositories import vendor_repo, user_repo
from app.core.security import verify_password
from app.core.cache import get_cache
from app.db.session import db


class VendorCachePolicy:
    LIST_NAMESPACE = "vendors:list"
    HOT_MAX_LIMIT = 50
    HOT_MAX_OFFSET = 40
    LIST_HOT_TTL = 120
    LIST_SEARCH_TTL = 60
    DETAIL_TTL = 180
    MISSING_TTL = 15

async def create_vendor(
        conn: asyncpg.Connection,
        owner_id: int,
        data: VendorCreateRequest
) -> dict:
    existing_owner = await vendor_repo.get_vendor_by_owner_id(conn, owner_id)
    if existing_owner:
        raise ConflictError(
            message="You already have a vendor store.",
            code="VENDOR_ALREADY_EXISTS"
        )

    existing_slug = await vendor_repo.get_vendor_by_slug(conn, data.slug)
    if existing_slug:
        raise ConflictError(
            message="This vendor slug is already taken.",
            code="VENDOR_SLUG_TAKEN"
        )

    vendor = await vendor_repo.create_vendor(
        conn=conn,
        owner_id=owner_id,
        title=data.title,
        slug=data.slug,
        description=data.description,
    )
    result = dict(vendor)

    cache = get_cache()
    await cache.delete_keys(f"vendor:slug:{result['slug'].strip()}")
    await cache.bump_namespace_version(VendorCachePolicy.LIST_NAMESPACE)
    return result


async def list_active_vendors(
        #without conn
        q: str | None = None,
        limit: int = 20,
        offset: int = 0,
) -> list[dict]:
    async def load_from_db() -> list[dict]:
        async with db.get_pool().acquire() as conn:
            rows = await vendor_repo.list_vendors(
                conn,
                q,
                limit,
                offset
            )
            return [dict(row) for row in rows]

    if limit > VendorCachePolicy.HOT_MAX_LIMIT or offset > VendorCachePolicy.HOT_MAX_OFFSET:
        return await load_from_db()

    cache = get_cache()
    version = await cache.get_namespace_version(VendorCachePolicy.LIST_NAMESPACE)
    key = cache.build_list_key(
        VendorCachePolicy.LIST_NAMESPACE,
        version,
        {
            "q": q,
            "limit": limit,
            "offset": offset,
        },
    )
    ttl = (
        VendorCachePolicy.LIST_SEARCH_TTL
        if (q and q.strip())
        else VendorCachePolicy.LIST_HOT_TTL
    )

    return await cache.get_or_load(
        key=key,
        ttl=ttl,
        loader=load_from_db,
        use_lock=(offset == 0),
    )


async def get_vendor_by_slug(
        #without conn
        slug: str
) -> dict:
    normalized_slug = slug.strip()

    async def load_from_db() -> dict | None:
        async with db.get_pool().acquire() as conn:
            vendor = await vendor_repo.get_vendor_by_slug(conn, normalized_slug)
            if not vendor or not vendor["is_active"]:
                return None
            return dict(vendor)

    vendor = await get_cache().get_or_load(
        key=f"vendor:slug:{normalized_slug}",
        ttl=VendorCachePolicy.DETAIL_TTL,
        loader=load_from_db,
        missing_ttl=VendorCachePolicy.MISSING_TTL,
    )
    if vendor is None:
        raise NotFoundError(
            message="Vendor not found.",
            code="VENDOR_NOT_FOUND"
        )
    return vendor


async def update_vendor(
        conn: asyncpg.Connection,
        vendor_id: int,
        current_user: dict,
        data: VendorUpdateRequest
) -> dict:
    vendor = await vendor_repo.get_vendor_by_id(conn, vendor_id)
    if not vendor:
        raise NotFoundError(
            message="Vendor not found.",
            code="VENDOR_NOT_FOUND"
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=vendor["owner_id"],
        message="You don't have permission to update this vendor.",
        code="VENDOR_PERMISSION_DENIED",
    )

    updated = await vendor_repo.update_vendor(
        conn=conn,
        vendor_id=vendor_id,
        title=data.title,
        description=data.description,
        is_active=data.is_active,
    )

    assert updated is not None
    result = dict(updated)

    cache = get_cache()
    await cache.delete_keys(f"vendor:slug:{vendor['slug'].strip()}")
    await cache.bump_namespace_version(VendorCachePolicy.LIST_NAMESPACE)
    if vendor["is_active"] != result["is_active"] or vendor["title"] != result["title"]:
        await cache.bump_namespace_version("products:list")
    return result


async def get_my_vendor(
        conn: asyncpg.Connection,
        owner_id: int
) -> dict:
    vendor = await vendor_repo.get_vendor_by_owner_id(
        conn=conn,
        owner_id=owner_id
    )
    if not vendor:
        raise NotFoundError(
            message="Vendor not found.",
            code="VENDOR_NOT_FOUND"
        )
    return dict(vendor)


async def delete_vendor(
        conn: asyncpg.Connection,
        vendor_id: int,
        current_user: dict,
        password: str
) -> dict:
    vendor = await vendor_repo.get_vendor_by_id(conn, vendor_id)
    if not vendor or not vendor["is_active"]:
        raise NotFoundError(
            message="Vendor not found.",
            code="VENDOR_NOT_FOUND"
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=vendor["owner_id"],
        message="You don't have permission to delete this vendor.",
        code="VENDOR_PERMISSION_DENIED",
    )

    user = await user_repo.get_user_by_id(conn, current_user["id"])
    if not user or not await asyncio.to_thread(verify_password, password, user["hash_password"]):
        raise UnauthorizedError(
            message="Invalid password.",
            code="INVALID_PASSWORD"
        )

    deactivated = await vendor_repo.deactivate_vendor(conn, vendor_id)
    assert deactivated is not None
    result = dict(deactivated)

    cache = get_cache()
    await cache.delete_keys(f"vendor:slug:{vendor['slug'].strip()}")
    await cache.bump_namespace_version(VendorCachePolicy.LIST_NAMESPACE)
    await cache.bump_namespace_version("products:list")
    return result


async def get_product_vendor(conn: asyncpg.Connection, product_id: int) -> dict:
    vendor = await vendor_repo.get_vendor_by_product_id(conn, product_id)
    if not vendor:
        raise NotFoundError("Vendor not found.", "VENDOR_NOT_FOUND")
    return dict(vendor)
