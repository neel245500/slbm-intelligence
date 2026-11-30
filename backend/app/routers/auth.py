from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import Profile, UserRole
from app.schemas.auth import (
    RegisterRequest, LoginRequest, GoogleAuthRequest, ForgotPasswordRequest,
    ProfileResponse, TokenResponse
)
from app.services.auth_service import AuthService
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else None
    user = await AuthService.register_user(
        email=req.email,
        full_name=req.full_name,
        password=req.password,
        company_name=req.company_name,
        db=db,
        ip_address=ip
    )
    token = AuthService.create_access_token(
        data={"sub": user.id, "email": user.email, "role": user.role.value}
    )
    return TokenResponse(
        access_token=token,
        user=ProfileResponse.model_validate(user)
    )

@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Profile).where(Profile.email == req.email.lower().strip()))
    user = res.scalars().first()

    if not user or not AuthService.verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Please contact administrator.",
        )

    token = AuthService.create_access_token(
        data={"sub": user.id, "email": user.email, "role": user.role.value}
    )
    return TokenResponse(
        access_token=token,
        user=ProfileResponse.model_validate(user)
    )

@router.post("/google", response_model=TokenResponse)
async def google_auth(req: GoogleAuthRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if not req.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is required from OAuth provider."
        )
    
    ip = request.client.host if request.client else None
    user = await AuthService.google_auth(
        email=req.email,
        full_name=req.full_name or req.email.split("@")[0],
        avatar_url=req.avatar_url,
        db=db,
        ip_address=ip
    )
    token = AuthService.create_access_token(
        data={"sub": user.id, "email": user.email, "role": user.role.value}
    )
    return TokenResponse(
        access_token=token,
        user=ProfileResponse.model_validate(user)
    )

@router.get("/me", response_model=ProfileResponse)
async def get_current_profile(current_user: Profile = Depends(AuthService.get_current_user)):
    return ProfileResponse.model_validate(current_user)

@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Profile).where(Profile.email == req.email.lower().strip()))
    user = res.scalars().first()
    # Always return success message to prevent user enumeration
    return {
        "message": "If an account exists with this email address, password reset instructions have been dispatched."
    }
