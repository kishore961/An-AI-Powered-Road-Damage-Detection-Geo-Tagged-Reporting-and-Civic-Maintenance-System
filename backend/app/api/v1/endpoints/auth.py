"""Authentication endpoints: register, user login, admin login, me, logout, RBAC check."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.admin_log import AdminLog
from app.models.user import User
from app.schemas.auth import (
    MessageResponse,
    TokenResponse,
    UserLoginRequest,
    UserPublicResponse,
    UserRegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _authenticate_credentials(db: Session, email: str, password: str) -> User:
    """Verify email + password and ensure the account is active."""
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    return user


def _build_token_response(user: User) -> TokenResponse:
    token, expires_in_minutes = create_access_token(
        user_id=user.id,
        role=user.role,
        email=user.email,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in_minutes=expires_in_minutes,
        user=UserPublicResponse.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account",
)
def register_user(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Create a new citizen (`role='user'`) account with Argon2id password hashing."""
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone.strip() if payload.phone else None,
        hashed_password=hash_password(payload.password),
        role="user",  # Always enforced server-side
        is_active=True,
        address=payload.address.strip() if payload.address else None,
        city=payload.city.strip() if payload.city else None,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _build_token_response(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User login (returns JWT access token)",
)
def login_user(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an active user and issue a signed JWT access token."""
    user = _authenticate_credentials(db, payload.email, payload.password)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return _build_token_response(user)


@router.post(
    "/admin/login",
    response_model=TokenResponse,
    summary="Administrator login (requires admin role)",
)
def login_admin(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an administrator and record the login event in `admin_logs`."""
    user = _authenticate_credentials(db, payload.email, payload.password)
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    client_ip = request.client.host if request.client else None
    db.add(
        AdminLog(
            admin_id=user.id,
            action="ADMIN_LOGIN",
            entity_type="system",
            entity_id=user.id,
            details={"email": user.email},
            ip_address=client_ip,
        )
    )
    db.commit()
    db.refresh(user)
    return _build_token_response(user)


@router.get(
    "/me",
    response_model=UserPublicResponse,
    summary="Get current authenticated user profile",
)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> UserPublicResponse:
    """Return the authenticated user's profile using their Bearer JWT."""
    return UserPublicResponse.model_validate(current_user)


@router.get(
    "/admin/verify",
    response_model=UserPublicResponse,
    summary="Verify administrator JWT and role",
)
def verify_admin_session(
    admin_user: User = Depends(require_admin),
) -> UserPublicResponse:
    """Protected endpoint proving role-based access control for administrators."""
    return UserPublicResponse.model_validate(admin_user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout (client discards stateless JWT)",
)
def logout(
    _current_user: User = Depends(get_current_user),
) -> MessageResponse:
    """Confirm logout. Because JWTs are stateless, clients must remove the stored token."""
    return MessageResponse(message="Logged out successfully. Please discard your access token.")
