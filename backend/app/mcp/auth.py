from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.models.user import User, UserRole


def authenticate_mcp_user(db: Session, auth_token: str) -> User:
    """Validate JWT inside MCP tool execution and resolve the active User."""
    if not auth_token or not auth_token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required for MCP tool execution.",
        )

    try:
        payload = decode_access_token(auth_token.strip())
        user_id = int(payload["sub"])
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user not found or inactive.",
        )
    return user


def authorize_roles(user: User, allowed_roles: tuple[UserRole, ...]) -> None:
    """Ensure the authenticated user holds one of the allowed roles."""
    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to execute this tool.",
        )
