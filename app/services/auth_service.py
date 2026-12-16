
from fastapi import HTTPException, status
import asyncpg

from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import user_repo
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest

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
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered."
        )

    hashed_pw = hash_password(data.password)
    user = await user_repo.create_user(
        conn=conn,
        username=data.username,
        email=str((data.email)),
        password_hash=hashed_pw,
        city=data.city,
    )
    return dict(user)

async def login_user(
        conn: asyncpg.Connection,
        data: UserLoginRequest
) -> TokenResponse:
    user = await user_repo.get_user_by_username(
        conn,
        data.username
    )

    if not user or not verify_password(data.password, user['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password."
        )

    token = create_access_token(subject=user['id'])
    return TokenResponse(access_token=token)
