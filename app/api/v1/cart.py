
from fastapi import APIRouter, Depends, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.services import cart_service
from app.schemas.cart_schema import (
    CartClearResponse,
    CartItemAddRequest,
    CartItemResponse,
    CartItemUpdateRequest,
    CartResponse
)

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.post("/items", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
async def add_item_to_cart(
        data: CartItemAddRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await cart_service.add_to_cart(
        conn=conn,
        user_id=current_user["id"],
        data=data
    )


@router.get("", response_model=CartResponse, status_code=status.HTTP_200_OK)
async def get_my_cart(
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await cart_service.get_my_cart(
        conn=conn,
        user_id=current_user["id"],
    )

@router.patch("/items/{product_id}", response_model=CartItemResponse, status_code=status.HTTP_200_OK)
async def update_cart_item(
        product_id: int,
        data: CartItemUpdateRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await cart_service.update_cart_item(
        conn=conn,
        user_id=current_user["id"],
        product_id=product_id,
        data=data
    )

@router.delete("/items/{product_id}", response_model=CartItemResponse, status_code=status.HTTP_200_OK)
async def remove_cart_item(
        product_id: int,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await cart_service.remove_cart_item(
        conn=conn,
        user_id=current_user["id"],
        product_id=product_id
    )

@router.delete("", response_model=CartClearResponse, status_code=status.HTTP_200_OK)
async def clear_my_cart(
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await cart_service.clear_my_cart(
        conn=conn,
        user_id=current_user["id"],
    )
