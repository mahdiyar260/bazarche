
from datetime import datetime
from pydantic import BaseModel, Field


class ProductCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    price: int = Field(ge=0)
    stock: int = Field(default=0, ge=0)

class ProductUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    price: int | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

class ProductResponse(BaseModel):
    images: list[str] = Field(default_factory=list)
    id: int
    vendor_id: int
    title: str
    description: str | None
    price: int
    stock: int
    rating: float
    sales_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

class ProductRatingRequest(BaseModel):
    score: int = Field(ge=1, le=5)

class ProductRatingResponse(BaseModel):
    product_id: int
    score: int
    rating: float
    rating_count: int
    updated_at: datetime
