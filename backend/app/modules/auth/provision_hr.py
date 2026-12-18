import getpass
import os
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.user import User, UserRole
from app.modules.auth.schemas import _normalize_and_validate_email

MAX_PREDEFINED_HR_ACCOUNTS = 2


def provision_hr_accounts(
    db: Session,
    accounts: list[tuple[str, str, str]],
) -> list[dict[str, object]]:
    """
    Idempotently provision up to two predefined HR accounts.

    Never overwrites existing passwords or roles.
    Returns a status report per account: 'created', 'already_exists', or 'requires_admin_review'.
    """
    if not accounts:
        raise ValueError("At least one HR account must be provided.")
    if len(accounts) > MAX_PREDEFINED_HR_ACCOUNTS:
        raise ValueError(f"At most {MAX_PREDEFINED_HR_ACCOUNTS} predefined HR accounts are supported.")

    current_hr_count = db.execute(
        select(func.count(User.id)).where(User.role == UserRole.HR)
    ).scalar_one()

    seen_emails: set[str] = set()
    results: list[dict[str, object]] = []

    for full_name, email, password in accounts:
        cleaned_name = (full_name or "").strip()
        if len(cleaned_name) < 2:
            raise ValueError("HR full name must be at least 2 characters.")

        normalized_email = _normalize_and_validate_email(email)
        if normalized_email in seen_emails:
            raise ValueError(f"Duplicate email in provisioning batch: {normalized_email}")
        seen_emails.add(normalized_email)

        existing = db.execute(
            select(User).where(User.email == normalized_email)
        ).scalar_one_or_none()

        if existing is not None:
            if existing.role == UserRole.HR:
                results.append(
                    {
                        "email": normalized_email,
                        "status": "already_exists",
                        "user_id": existing.id,
                        "message": "HR account already exists; password and role preserved.",
                    }
                )
            else:
                results.append(
                    {
                        "email": normalized_email,
                        "status": "requires_admin_review",
                        "user_id": existing.id,
                        "message": (
                            f"Email exists with role '{existing.role.value}'; "
                            "requires administrative review."
                        ),
                    }
                )
            continue

        if current_hr_count >= MAX_PREDEFINED_HR_ACCOUNTS:
            raise ValueError(
                f"Cannot create '{normalized_email}': maximum of "
                f"{MAX_PREDEFINED_HR_ACCOUNTS} HR accounts already provisioned."
            )

        if not password or len(password) < 8:
            raise ValueError(f"Password for '{normalized_email}' must be at least 8 characters.")

        user = User(
            full_name=cleaned_name,
            email=normalized_email,
            hashed_password=hash_password(password),
            role=UserRole.HR,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        current_hr_count += 1

        results.append(
            {
                "email": normalized_email,
                "status": "created",
                "user_id": user.id,
                "message": "HR account created successfully.",
            }
        )

    return results


def _collect_env_accounts() -> list[tuple[str, str, str]]:
    accounts: list[tuple[str, str, str]] = []
    for idx in (1, 2):
        email = os.getenv(f"SEAGUIDE_HR{idx}_EMAIL", "").strip()
        password = os.getenv(f"SEAGUIDE_HR{idx}_PASSWORD", "")
        name = os.getenv(f"SEAGUIDE_HR{idx}_NAME", "").strip() or f"HR Manager {idx}"
        if email or password:
            accounts.append((name, email, password))
    return accounts


def main() -> int:
    """Interactive or env-driven CLI to provision 1 or 2 company HR accounts."""
    init_db()
    accounts = _collect_env_accounts()

    if not accounts:
        count_raw = input("How many HR accounts to provision (1 or 2)? [1]: ").strip() or "1"
        if count_raw not in ("1", "2"):
            print("Error: Please enter 1 or 2.", file=sys.stderr)
            return 1
        for idx in range(1, int(count_raw) + 1):
            print(f"\n--- HR Account {idx} ---")
            name = input(f"Full name [HR Manager {idx}]: ").strip() or f"HR Manager {idx}"
            email = input("Email: ").strip()
            password = getpass.getpass("Password (min 8 chars, hidden): ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                print("Error: Passwords do not match.", file=sys.stderr)
                return 1
            accounts.append((name, email, password))

    with SessionLocal() as db:
        try:
            report = provision_hr_accounts(db, accounts)
        except ValueError as exc:
            print(f"Provisioning failed: {exc}", file=sys.stderr)
            return 1

    for item in report:
        print(f"[{item['status']}] {item['email']} - {item['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
