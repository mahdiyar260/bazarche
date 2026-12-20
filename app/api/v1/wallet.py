
from fastapi import APIRouter, Depends, Query, status
import asyncpg

from app.api.dependencies import get_current_user, get_db
from app.services import wallet_service
from app.schemas.wallet_schema import (
    WalletTopUpRequest,
    WalletBalanceResponse,
    WalletTransactionResponse,
    WalletTopUpResponse
)

router = APIRouter(prefix="/wallet", tags=["Wallet"])


@router.post("/topup", response_model=WalletTopUpResponse, status_code=status.HTTP_201_CREATED)
async def top_up_my_wallet(
        data: WalletTopUpRequest,
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await wallet_service.top_up_wallet(
        conn=conn,
        user_id=current_user["id"],
        data=data,
    )

@router.get("/balance", response_model=WalletBalanceResponse, status_code=status.HTTP_200_OK)
async def get_my_balance(
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await wallet_service.get_balance(
        conn=conn,
        user_id=current_user["id"],
    )

@router.get("/transactions", response_model=list[WalletTransactionResponse], status_code=status.HTTP_200_OK)
async def list_my_transactions(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        conn: asyncpg.Connection = Depends(get_db),
        current_user: dict = Depends(get_current_user),
):
    return await wallet_service.list_my_transactions(
        conn=conn,
        user_id=current_user["id"],
        limit=limit,
        offset=offset,
    )
