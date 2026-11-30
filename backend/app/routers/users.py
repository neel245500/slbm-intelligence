from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models.user import Profile, UserRole, AuditLog
from app.schemas.auth import ProfileResponse, UserRoleUpdateRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["User Management"])

@router.get("", response_model=List[ProfileResponse])
async def list_users(
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only Admins can view user management.")

    res = await db.execute(select(Profile).order_by(desc(Profile.created_at)))
    return [ProfileResponse.model_validate(u) for u in res.scalars().all()]

@router.put("/{user_id}/role", response_model=ProfileResponse)
async def update_user_role(
    user_id: str,
    req: UserRoleUpdateRequest,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admins can modify user roles.")

    user = await db.get(Profile, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    old_role = user.role
    user.role = req.role

    # Audit log
    audit = AuditLog(
        user_id=current_user.id,
        action="UPDATE_USER_ROLE",
        resource_type="Profile",
        resource_id=user.id,
        details_json=f'{{"target_user": "{user.email}", "old_role": "{old_role.value}", "new_role": "{req.role.value}"}}'
    )
    db.add(audit)
    await db.commit()
    await db.refresh(user)

    return ProfileResponse.model_validate(user)
