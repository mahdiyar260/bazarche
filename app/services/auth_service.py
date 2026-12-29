
import asyncpg
import asyncio

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import user_repo
from app.schemas.auth_schema import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest
)

async def register_user(
        conn: asyncpg.Connection,
        data: UserRegisterRequest
) -> dict:
    existing = await user_repo.get_user_by_username_or_email(
        conn,
        data.username,
        str(data.email)
    )

    if existing:
        raise ConflictError(
            message="Username or email already registered.",
            code="USER_ALREADY_EXISTS"
        )

    hashed_pw = await asyncio.to_thread(hash_password, data.password)
    user = await user_repo.create_user(
        conn=conn,
        username=data.username,
        email=str(data.email),
        password_hash=hashed_pw,
        city=data.city,
    )
    return dict(user)

async def login_user(
        conn: asyncpg.Connection,
        data: UserLoginRequest
) -> TokenResponse:
    user = await user_repo.get_user_by_username(conn, data.username)

    if not user or not user["is_active"] or not await asyncio.to_thread(verify_password, data.password, user["password_hash"]):
        raise UnauthorizedError(
            message="Incorrect username or password.",
            code="INVALID_CREDENTIALS"
        )

    token = create_access_token(subject=user['id'])
    return TokenResponse(access_token=token)
