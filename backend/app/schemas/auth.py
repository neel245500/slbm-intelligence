from typing import Optional
from pydantic import BaseModel, EmailStr
from app.models.user import UserRole

class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    company_name: Optional[str] = None
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class GoogleAuthRequest(BaseModel):
    credential: Optional[str] = None # Google ID token or Supabase OAuth access token
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    company_name: Optional[str] = None
    role: UserRole
    is_verified: bool
    is_active: bool
    avatar_url: Optional[str] = None
    auth_provider: str

    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: ProfileResponse

class UserRoleUpdateRequest(BaseModel):
    role: UserRole
