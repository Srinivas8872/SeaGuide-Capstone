import getpass
import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.user import User, UserRole
from app.modules.auth.schemas import _normalize_and_validate_email


class BootstrapAlreadyExistsError(RuntimeError):
    """Raised when attempting to bootstrap after an HR or Admin account already exists."""


def bootstrap_initial_admin(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    role: UserRole = UserRole.ADMIN,
) -> User:
    """Create the initial HR or Admin account if none exists yet."""
    if role not in (UserRole.HR, UserRole.ADMIN):
        raise ValueError("Initial bootstrap role must be 'HR' or 'Admin'.")

    cleaned_name = (full_name or "").strip()
    if len(cleaned_name) < 2:
        raise ValueError("Full name must be at least 2 characters.")

    normalized_email = _normalize_and_validate_email(email)

    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    existing_privileged = db.execute(
        select(User.id).where(User.role.in_([UserRole.HR, UserRole.ADMIN]))
    ).first()
    if existing_privileged is not None:
        raise BootstrapAlreadyExistsError(
            "An HR or Admin account already exists. Initial bootstrap is disabled."
        )

    existing_email = db.execute(
        select(User.id).where(User.email == normalized_email)
    ).first()
    if existing_email is not None:
        raise ValueError("An account with this email already exists.")

    user = User(
        full_name=cleaned_name,
        email=normalized_email,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def main() -> int:
    """Interactive or env-driven CLI for one-time HR/Admin account creation."""
    init_db()

    env_email = os.getenv("SEAGUIDE_INIT_ADMIN_EMAIL", "").strip()
    env_password = os.getenv("SEAGUIDE_INIT_ADMIN_PASSWORD", "")
    env_name = os.getenv("SEAGUIDE_INIT_ADMIN_NAME", "").strip()
    env_role = os.getenv("SEAGUIDE_INIT_ADMIN_ROLE", "").strip()

    full_name = env_name or input("Full name [SeaGuide Admin]: ").strip() or "SeaGuide Admin"
    email = env_email or input("Admin/HR email: ").strip()
    role_raw = env_role or input("Role (Admin/HR) [Admin]: ").strip() or "Admin"

    role_map = {"admin": UserRole.ADMIN, "hr": UserRole.HR}
    role = role_map.get(role_raw.lower())
    if role is None:
        print("Error: Role must be 'Admin' or 'HR'.", file=sys.stderr)
        return 1

    if env_password:
        password = env_password
    else:
        password = getpass.getpass("Password (min 8 chars, hidden): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    with SessionLocal() as db:
        try:
            user = bootstrap_initial_admin(
                db=db,
                full_name=full_name,
                email=email,
                password=password,
                role=role,
            )
        except (BootstrapAlreadyExistsError, ValueError) as exc:
            print(f"Bootstrap refused: {exc}", file=sys.stderr)
            return 1

    print(
        f"Initial {user.role.value} account created successfully "
        f"(id={user.id}, email={user.email})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
