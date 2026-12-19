"""Create or update a local administrator account for development use.

Usage (from backend/):
    python ..\\scripts\\create_admin.py <username> <password>

The account is created with an Argon2 password hash and the `admin` role.
Running it again for the same username resets the password and re-enables the account.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT / "backend")

from sqlalchemy import select
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.entities import User, UserRole


def main() -> None:
    if len(sys.argv) != 3:
        print("usage: python create_admin.py <username> <password>")
        raise SystemExit(2)
    username = sys.argv[1].strip().lower()
    password = sys.argv[2]
    if len(username) < 3 or len(password) < 8:
        print("username must be >= 3 chars and password >= 8 chars")
        raise SystemExit(2)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = User(username=username, password_hash=hash_password(password), is_active=True)
            db.add(user)
            db.flush()
            action = "created"
        else:
            user.password_hash = hash_password(password)
            user.is_active = True
            action = "password reset"
        if not db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role == "admin")):
            db.add(UserRole(user_id=user.id, role="admin"))
        db.commit()
        print(f"admin '{username}' {action}; role=admin")


if __name__ == "__main__":
    main()
