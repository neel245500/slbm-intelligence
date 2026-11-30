from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.models.user import Profile, UserRole, AuditLog
from app.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_bearer = HTTPBearer(auto_error=False)

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        if not hashed_password:
            return False
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> Optional[Dict[str, Any]]:
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except jwt.PyJWTError:
            # Check if token is a Supabase JWT
            if settings.SUPABASE_JWT_SECRET:
                try:
                    payload = jwt.decode(
                        token,
                        settings.SUPABASE_JWT_SECRET,
                        algorithms=["HS256"],
                        audience="authenticated"
                    )
                    return payload
                except jwt.PyJWTError:
                    return None
            return None

    @classmethod
    async def get_current_user(
        cls,
        auth_header: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
        db: AsyncSession = Depends(get_db)
    ) -> Profile:
        if not auth_header or not auth_header.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated. Bearer token missing.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = auth_header.credentials
        payload = cls.decode_token(token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_id = payload.get("sub") or payload.get("id")
        email = payload.get("email")

        # Query user
        stmt = select(Profile).where((Profile.id == user_id) | (Profile.email == email))
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found or has been deactivated.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated.",
            )

        return user

    @classmethod
    async def require_roles(cls, required_roles: list[UserRole]):
        async def role_checker(current_user: Profile = Depends(cls.get_current_user)) -> Profile:
            if current_user.role not in required_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. Requires one of roles: {[r.value for r in required_roles]}",
                )
            return current_user
        return role_checker

    @classmethod
    async def register_user(
        cls,
        email: str,
        full_name: str,
        password: str,
        company_name: Optional[str],
        db: AsyncSession,
        ip_address: Optional[str] = None
    ) -> Profile:
        # Check existing
        existing = await db.execute(select(Profile).where(Profile.email == email.lower()))
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email address already exists.",
            )

        # Check total users to determine first user bootstrap
        count_query = await db.execute(select(func.count(Profile.id)))
        total_users = count_query.scalar_one()

        # Secure owner bootstrap: First registered user becomes SUPER_ADMIN, others ANALYST
        role = UserRole.SUPER_ADMIN if total_users == 0 else UserRole.ANALYST

        new_user = Profile(
            email=email.lower().strip(),
            full_name=full_name.strip(),
            company_name=company_name.strip() if company_name else None,
            hashed_password=cls.hash_password(password),
            role=role,
            is_verified=True, # Auto-verify for streamlined onboarding
            auth_provider="email"
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        # Audit log
        audit = AuditLog(
            user_id=new_user.id,
            action="USER_REGISTRATION",
            resource_type="Profile",
            resource_id=new_user.id,
            details_json=f'{{"email": "{new_user.email}", "role": "{new_user.role.value}"}}',
            ip_address=ip_address
        )
        db.add(audit)
        await db.commit()

        return new_user

    @classmethod
    async def google_auth(
        cls,
        email: str,
        full_name: str,
        avatar_url: Optional[str],
        db: AsyncSession,
        ip_address: Optional[str] = None
    ) -> Profile:
        email = email.lower().strip()
        result = await db.execute(select(Profile).where(Profile.email == email))
        user = result.scalars().first()

        if not user:
            # Check user count for role bootstrap
            count_query = await db.execute(select(func.count(Profile.id)))
            total_users = count_query.scalar_one()
            role = UserRole.SUPER_ADMIN if total_users == 0 else UserRole.ANALYST

            user = Profile(
                email=email,
                full_name=full_name or email.split("@")[0],
                avatar_url=avatar_url,
                role=role,
                is_verified=True,
                auth_provider="google"
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)

            audit = AuditLog(
                user_id=user.id,
                action="GOOGLE_OAUTH_SIGNUP",
                resource_type="Profile",
                resource_id=user.id,
                details_json=f'{{"email": "{user.email}", "provider": "google"}}',
                ip_address=ip_address
            )
            db.add(audit)
            await db.commit()
        else:
            if avatar_url and not user.avatar_url:
                user.avatar_url = avatar_url
                await db.commit()

        return user
