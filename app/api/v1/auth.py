
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import APIRouter, Depends, status
import asyncpg

from app.schemas.user_schema import UserResponse
from app.api.dependencies import get_db
from app.services import auth_service
from app.schemas.auth_schema import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
        data: UserRegisterRequest,
        conn: asyncpg.Connection = Depends(get_db)
):
    return await auth_service.register_user(conn, data)

@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        conn: asyncpg.Connection = Depends(get_db)
):
    login_data = UserLoginRequest(
        username=form_data.username,
        password=form_data.password,
    )
    return await auth_service.login_user(conn, login_data)
