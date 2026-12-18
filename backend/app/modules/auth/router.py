from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, generate_csrf_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.modules.auth.dependencies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    get_current_user,
    require_roles,
    verify_csrf_for_cookie_auth,
)
from app.modules.auth.schemas import (
    AuthResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.modules.auth.service import authenticate_user, register_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    """Register a new Employee user account."""
    user = register_user(db, payload)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: UserLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate a user, issue a JWT, and set HttpOnly + CSRF cookies."""
    settings = get_settings()
    user = authenticate_user(db, payload.email, payload.password)
    access_token = create_access_token(subject=str(user.id), role=user.role.value)
    csrf_token = generate_csrf_token()
    max_age = settings.access_token_expire_minutes * 60

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=max_age,
        path="/",
    )

    return AuthResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
def logout(
    response: Response,
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> dict[str, str]:
    """Clear authentication and CSRF cookies."""
    response.delete_cookie(key=ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.get("/admin/users", response_model=list[UserResponse])
def list_users_for_admin(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[UserResponse]:
    """Admin-only endpoint returning registered user accounts (never exposes password hashes)."""
    users = db.execute(select(User).order_by(User.id.asc())).scalars().all()
    return [UserResponse.model_validate(u) for u in users]
