import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    phone: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: "UserProfile"


class UserProfile(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    organisation_id: Optional[uuid.UUID] = None
    phone: Optional[str] = None
    is_active: bool
    is_demo: bool
    permissions: List[str] = []
    last_login_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class UserUpdateRoleRequest(BaseModel):
    role: str
    is_active: Optional[bool] = None
