"""Expire eligible quotes in place; retain rows and record the system action."""
import os, sys
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"));os.chdir(ROOT/"backend")
from app.core.security import phone_hash, market_today
from app.db.session import SessionLocal
from app.models.entities import Quote, QuoteAuditLog, User, UserRole

today=market_today()
with SessionLocal() as db:
    actor=db.scalar(select(User).where(User.phone_hash==phone_hash("system:quote-expiry")))
    if not actor:
        actor=User(phone_hash=phone_hash("system:quote-expiry"),phone_masked="系统自动任务",is_active=True)
        db.add(actor);db.flush();db.add(UserRole(user_id=actor.id,role="system"))
    rows=list(db.scalars(select(Quote).where(Quote.expires_at<today,Quote.audit_status.in_(["pending","approved","flagged"]))))
    for quote in rows:
        old=quote.audit_status;quote.audit_status="expired";quote.updated_at=datetime.now(timezone.utc)
        db.add(QuoteAuditLog(quote_id=quote.id,actor_id=actor.id,old_status=old,new_status="expired",reason="Automatic quote expiry policy"))
    db.commit()
print(f"Expired {len(rows)} quotes as of {today}; quote history was retained.")
