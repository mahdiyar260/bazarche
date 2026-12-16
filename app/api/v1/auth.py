
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import APIRouter, Depends, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.services import auth_service
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse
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

@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_me(
        current_user: dict = Depends(get_current_user),
):
    return dict(current_user)
