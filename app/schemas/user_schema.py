
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class UserUpdateRequest(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=50)

class UserDeleteRequest(BaseModel):
    password: str = Field(min_length=6, max_length=150)

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    city: str | None
    wallet_balance: int
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
