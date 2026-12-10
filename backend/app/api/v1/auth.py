import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.config import settings
from app.core.permissions import Permission, RoleName, get_permissions_for_role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.events.bus import record_audit
from app.models.users import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfile,
    UserUpdateRoleRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_profile(user: User) -> UserProfile:
    perms = sorted([p.value for p in get_permissions_for_role(user.role)])
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        organisation_id=user.organisation_id,
        phone=user.phone,
        is_active=user.is_active,
        is_demo=user.is_demo,
        permissions=perms,
        last_login_at=user.last_login_at,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = (await db.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    await record_audit(
        db,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=str(user.id),
        actor_id=user.id,
        actor_email=user.email,
        actor_role=user.role,
    )
    await db.commit()

    access = create_access_token(
        subject=str(user.id),
        role=user.role,
        organisation_id=str(user.organisation_id) if user.organisation_id else None,
    )
    refresh = create_refresh_token(subject=str(user.id))

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_profile(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    email_lower = payload.email.lower()
    existing = (await db.execute(select(User).where(User.email == email_lower))).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # New self-registered users always receive VIEWER role; elevation requires SUPER_ADMIN
    user = User(
        email=email_lower,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=RoleName.VIEWER.value,
        phone=payload.phone,
        is_active=True,
        is_demo=False,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()

    await record_audit(
        db,
        action="USER_REGISTERED",
        entity_type="user",
        entity_id=str(user.id),
        actor_id=user.id,
        actor_email=user.email,
        actor_role=user.role,
    )
    await db.commit()

    access = create_access_token(subject=str(user.id), role=user.role)
    refresh = create_refresh_token(subject=str(user.id))
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_profile(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh":
            raise ValueError("Invalid token type")
        user_id = uuid.UUID(decoded["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    access = create_access_token(
        subject=str(user.id),
        role=user.role,
        organisation_id=str(user.organisation_id) if user.organisation_id else None,
    )
    new_refresh = create_refresh_token(subject=str(user.id), token_family=decoded.get("family"))
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_profile(user),
    )


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: User = Depends(get_current_user)) -> UserProfile:
    return _to_profile(current_user)


@router.get("/demo-accounts")
async def list_demo_accounts(db: AsyncSession = Depends(get_db)) -> List[dict]:
    """Return all 9 hackathon judge demo accounts (including dedicated demo SUPER_ADMIN)."""
    users = (
        await db.execute(
            select(User)
            .where(User.is_demo.is_(True))
            .order_by(User.role)
        )
    ).scalars().all()
    return [
        {
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_demo": u.is_demo,
        }
        for u in users
    ]


@router.get("/users", response_model=List[UserProfile])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.USER_MANAGE)),
) -> List[UserProfile]:
    users = (await db.execute(select(User).order_by(User.created_at.desc()))).scalars().all()
    return [_to_profile(u) for u in users]


@router.patch("/users/{user_id}/role", response_model=UserProfile)
async def update_user_role(
    user_id: uuid.UUID,
    payload: UserUpdateRoleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.USER_MANAGE)),
) -> UserProfile:
    try:
        RoleName(payload.role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role name.")

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if current_user.is_demo and not user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo accounts cannot modify non-demo production accounts.",
        )

    user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active

    await record_audit(
        db,
        action="USER_ROLE_UPDATED",
        entity_type="user",
        entity_id=str(user.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"new_role": payload.role, "demo_admin_action": current_user.is_demo},
    )
    await db.commit()
    await db.refresh(user)
    return _to_profile(user)
