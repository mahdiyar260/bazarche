
from fastapi import APIRouter, Depends, Query, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.services import order_service
from app.schemas.order_schema import (
    OrderCheckoutRequest,
    OrderDetailResponse,
    OrderResponse
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/checkout", response_model=OrderDetailResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
        data: OrderCheckoutRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await order_service.checkout(
        conn=conn,
        user_id=current_user["id"],
        data=data
    )

@router.get("", response_model=list[OrderResponse], status_code=status.HTTP_200_OK)
async def list_my_orders(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await order_service.list_my_orders(
        conn=conn,
        user_id=current_user["id"],
        limit=limit,
        offset=offset
    )

@router.get("/{order_id}", response_model=OrderDetailResponse, status_code=status.HTTP_200_OK)
async def get_order_detail(
        order_id: int,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await order_service.get_order_detail(
        conn=conn,
        order_id=order_id,
        current_user=current_user
    )
