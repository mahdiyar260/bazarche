
from pydantic import BaseModel, Field
from datetime import datetime


class OrderCheckoutRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=90)

class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    product_id: int
    vendor_id: int
    title: str
    quantity: int
    unit_price: int
    subtotal: int

class OrderResponse(BaseModel):
    id: int
    user_id: int
    total_amount: int
    status: str
    idempotency_key: str
    created_at: datetime

class OrderDetailResponse(OrderResponse):
    items: list[OrderItemResponse]
