
from fastapi import APIRouter, Depends, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.schemas.user_schema import (
    UserDeleteRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_me(
        current_user: dict = Depends(get_current_user),
):
    return dict(current_user)

@router.patch("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def update_me(
        data: UserUpdateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await user_service.update_user(
        conn=conn,
        user_id=current_user["id"],
        current_user=current_user,
        data=data,
    )

@router.delete("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def delete_me(
        data: UserDeleteRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await user_service.delete_user(
        conn=conn,
        user_id=current_user["id"],
        current_user=current_user,
        password=data.password,
    )
