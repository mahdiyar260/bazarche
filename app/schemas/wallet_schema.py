
from pydantic import BaseModel, Field
from datetime import datetime


class WalletTopUpRequest(BaseModel):
    amount: int = Field(gt=0)
    idempotency_key: str = Field(min_length=8, max_length=100)

class WalletBalanceResponse(BaseModel):
    user_id: int
    wallet_balance: int

class WalletTransactionResponse(BaseModel):
    id: int
    user_id: int
    order_id: int | None
    amount: int
    tx_type: str
    idempotency_key: str
    created_at: datetime

class WalletTopUpResponse(BaseModel):
    wallet_balance: int
    transaction: WalletTransactionResponse
