from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import decode_token
from app.models.entities import SessionToken, User, UserRole

bearer = HTTPBearer(auto_error=False)
def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if not credentials: raise HTTPException(401, "请先登录")
    payload = decode_token(credentials.credentials)
    if not payload: raise HTTPException(401, "登录已过期")
    session = db.scalar(select(SessionToken).where(SessionToken.token_jti == payload.get("jti"), SessionToken.revoked.is_(False)))
    user = db.get(User, payload.get("sub"))
    if not session or not user or not user.is_active: raise HTTPException(401, "登录状态无效")
    return user

def admin_user(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role == "admin")):
        raise HTTPException(403, "需要管理员权限")
    return user
