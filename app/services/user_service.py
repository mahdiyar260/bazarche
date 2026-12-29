import asyncio

import asyncpg

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.permissions import ensure_owner_or_admin
from app.schemas.user_schema import UserUpdateRequest
from app.core.security import verify_password
from app.repositories import user_repo


async def get_user_by_id(
        conn: asyncpg.Connection,
        user_id: int,
        current_user: dict
) -> dict:
    user = await user_repo.get_user_by_id(conn, user_id)
    if not user or not user["is_active"]:
        raise NotFoundError(
            message="User not found.",
            code="USER_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=user_id,
        message="You don't have permission to view this user.",
        code="USER_NOT_AUTHORIZED",
    )
    return dict(user)

async def update_user(
        conn: asyncpg.Connection,
        user_id: int,
        current_user: dict,
        data: UserUpdateRequest
) -> dict:
    user = await user_repo.get_user_by_id(conn, user_id)
    if not user or not user["is_active"]:
        raise NotFoundError(
            message="User not found.",
            code="USER_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=user_id,
        message="You don't have permission to update this user.",
        code="USER_NOT_AUTHORIZED",
    )

    if data.username is not None or data.email is not None:
        new_username = data.username if data.username is not None else user["username"]
        new_email = str(data.email) if data.email is not None else user["email"]
        existing = await user_repo.get_user_by_username_or_email(
            conn=conn,
            username=new_username,
            email=new_email,
        )
        if existing and existing["id"] != user_id:
            raise ConflictError(
                message="Username or email is already taken.",
                code="USER_ALREADY_EXISTS",
            )

    updated = await user_repo.update_user(
        conn=conn,
        user_id=user_id,
        username=data.username,
        email=str(data.email) if data.email is not None else None,
        city=data.city
    )
    assert updated is not None
    return dict(updated)

async def delete_user(
        conn: asyncpg.Connection,
        user_id: int,
        current_user: dict,
        password: str
) -> dict:
    user = await user_repo.get_user_by_id(conn, user_id)
    if not user or not user["is_active"]:
        raise NotFoundError(
            message="User not found.",
            code="USER_NOT_FOUND",
        )

    ensure_owner_or_admin(
        user=current_user,
        owner_id=user["id"],
        message="You don't have permission to delete this user.",
        code="USER_NOT_AUTHORIZED",
    )

    actor = await user_repo.get_user_by_id(conn, current_user["id"])
    if not actor or not await asyncio.to_thread(verify_password, password, actor["password_hash"]):
        raise UnauthorizedError(
            message="Invalid password.",
            code="INVALID_PASSWORD",
        )

    deactivated = await user_repo.deactivate_user(conn, user_id)
    assert deactivated is not None
    return dict(deactivated)
