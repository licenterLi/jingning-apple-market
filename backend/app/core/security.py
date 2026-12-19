import secrets
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from jose import jwt, JWTError
from pwdlib import PasswordHash
from app.core.config import settings

ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()
def hash_password(password: str) -> str: return password_hash.hash(password)
def verify_password(password: str, encoded: str) -> bool:
    try: return password_hash.verify(password, encoded)
    except Exception: return False
def market_today(): return datetime.now(ZoneInfo("Asia/Shanghai")).date()
def make_token(user_id: str, jti: str, role: str) -> tuple[str, datetime]:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub": user_id, "jti": jti, "role": role, "exp": expires}, settings.jwt_secret, algorithm=ALGORITHM), expires
def decode_token(token: str):
    try: return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError: return None
