
from datetime import datetime
from pydantic import BaseModel, Field


class VendorCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=150, pattern=r"^[a-z0-9-]+$")
    description: str | None = Field(default=None, max_length=1000)

class VendorUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None

class VendorResponse(BaseModel):
    id: int
    title: str
    slug: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

class VendorOwnerResponse(VendorResponse):
    owner_id: int

class VendorDeleteRequest(BaseModel):
    password: str = Field(min_length=6, max_length=150)