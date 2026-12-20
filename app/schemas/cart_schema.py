
from pydantic import BaseModel, Field
from datetime import datetime


class CartItemAddRequest(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(default=1, ge=1, le=100)

class CartItemUpdateRequest(BaseModel):
    quantity: int = Field(ge=1, le=100)

class CartItemResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    created_at: datetime

class CartItemDetailResponse(BaseModel):
    id: int
    product_id: int
    vendor_id: int
    title: str
    unit_price: int
    quantity: int
    stock: int
    subtotal: int
    is_available: bool
    created_at: datetime

class CartResponse(BaseModel):
    items: list[CartItemDetailResponse]
    total_items: int
    total_amount: int

class CartClearResponse(BaseModel):
    cleared_items: int
