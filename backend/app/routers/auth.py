from datetime import timedelta
from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from fastapi.responses import RedirectResponse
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

@router.get("/google/login")
async def google_oauth_login(
    request: Request,
    frontend_url: str = Query("http://localhost:3000")
):
    """Initiates real Google OAuth 2.0 Authorization Code flow."""
    fe_base = frontend_url.rstrip("/")
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return RedirectResponse(
            url=f"{fe_base}/login?error=Google+OAuth+is+not+configured+yet.+Please+set+GOOGLE_CLIENT_ID+and+GOOGLE_CLIENT_SECRET+in+Render+Environment."
        )

    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host", request.url.netloc))
    callback_uri = f"{proto}://{host}{settings.API_PREFIX}/auth/google/callback"

    params = urlencode({
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": callback_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
        "state": fe_base,
    })
    return RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}")

@router.get("/google/callback")
async def google_oauth_callback(
    request: Request,
    code: str = Query(None),
    state: str = Query("http://localhost:3000"),
    error: str = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Handles Google OAuth 2.0 callback, exchanges code for user info, and issues JWT."""
    fe_base = state.rstrip("/")
    if error or not code:
        return RedirectResponse(url=f"{fe_base}/login?error=Google+sign-in+was+cancelled+or+failed.")

    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return RedirectResponse(url=f"{fe_base}/login?error=Google+OAuth+credentials+missing+on+server.")

    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host", request.url.netloc))
    callback_uri = f"{proto}://{host}{settings.API_PREFIX}/auth/google/callback"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": callback_uri,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                return RedirectResponse(url=f"{fe_base}/login?error=Failed+to+verify+Google+authorization+code.")

            access_token = token_resp.json().get("access_token")
            userinfo_resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if userinfo_resp.status_code != 200:
                return RedirectResponse(url=f"{fe_base}/login?error=Failed+to+fetch+Google+user+profile.")

            profile_data = userinfo_resp.json()
            email = profile_data.get("email")
            full_name = profile_data.get("name") or (email.split("@")[0] if email else "User")
            avatar_url = profile_data.get("picture")

            if not email:
                return RedirectResponse(url=f"{fe_base}/login?error=Google+account+did+not+provide+an+email.")

            ip = request.client.host if request.client else None
            user = await AuthService.google_auth(
                email=email,
                full_name=full_name,
                avatar_url=avatar_url,
                db=db,
                ip_address=ip
            )
            jwt_token = AuthService.create_access_token(
                data={"sub": user.id, "email": user.email, "role": user.role.value}
            )
            return RedirectResponse(url=f"{fe_base}/login?token={jwt_token}")
    except Exception:
        return RedirectResponse(url=f"{fe_base}/login?error=Google+OAuth+exchange+error.")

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
