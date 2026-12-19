from datetime import date, datetime, timezone
from uuid import uuid4
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

def uid(): return str(uuid4())
def now(): return datetime.now(timezone.utc)

class County(Base):
    __tablename__ = "counties"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    geometry_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("administrative_sources.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

class Township(Base):
    __tablename__ = "townships"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    county_id: Mapped[str] = mapped_column(ForeignKey("counties.id"), index=True)
    code: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(30), default="township")
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    geometry_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Verified apple orchard area in mu; null means no verified figure on file.
    planting_area_mu: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("administrative_sources.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    __table_args__ = (UniqueConstraint("county_id", "name"),)

class Village(Base):
    __tablename__ = "villages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    township_id: Mapped[str] = mapped_column(ForeignKey("townships.id"), index=True)
    code: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(30), default="administrative_village")
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    longitude: Mapped[float | None] = mapped_column(nullable=True)
    latitude: Mapped[float | None] = mapped_column(nullable=True)
    geometry_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("administrative_sources.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    __table_args__ = (UniqueConstraint("township_id", "name"),)

class AdministrativeSource(Base):
    __tablename__ = "administrative_sources"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    collection_date: Mapped[date] = mapped_column(Date, default=date.today)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

class VillageAlias(Base):
    __tablename__ = "village_aliases"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    village_id: Mapped[str] = mapped_column(ForeignKey("villages.id", ondelete="RESTRICT"), index=True)
    alias_name: Mapped[str] = mapped_column(String(120))
    alias_type: Mapped[str] = mapped_column(String(30), default="alternate")
    source_id: Mapped[str | None] = mapped_column(ForeignKey("administrative_sources.id"), nullable=True)

class AdministrativeChange(Base):
    __tablename__ = "administrative_changes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    area_type: Mapped[str] = mapped_column(String(20))
    area_id: Mapped[str] = mapped_column(String(36), index=True)
    old_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    new_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    change_type: Mapped[str] = mapped_column(String(30))
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("administrative_sources.id"), nullable=True)

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    username: Mapped[str | None] = mapped_column(String(80), unique=True, index=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone_hash: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    phone_masked: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class UserRole(Base):
    __tablename__ = "user_roles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(30), default="user")
    __table_args__ = (UniqueConstraint("user_id", "role"),)

class UserPermission(Base):
    __tablename__ = "user_permissions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    role: Mapped[str] = mapped_column(String(30), index=True)
    permission: Mapped[str] = mapped_column(String(100))
    __table_args__ = (UniqueConstraint("role", "permission"),)

class SessionToken(Base):
    __tablename__ = "user_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_jti: Mapped[str] = mapped_column(String(36), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

class VerificationCode(Base):
    __tablename__ = "verification_codes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    phone_hash: Mapped[str] = mapped_column(String(64), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class TransactionType(Base):
    __tablename__ = "transaction_types"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class AppleVariety(Base):
    __tablename__ = "apple_varieties"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class AppleGrade(Base):
    __tablename__ = "apple_grades"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class Quote(Base):
    __tablename__ = "apple_quotes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    county_id: Mapped[str] = mapped_column(ForeignKey("counties.id"), index=True)
    township_id: Mapped[str] = mapped_column(ForeignKey("townships.id"), index=True)
    village_id: Mapped[str | None] = mapped_column(ForeignKey("villages.id"), nullable=True, index=True)
    transaction_type_id: Mapped[str] = mapped_column(ForeignKey("transaction_types.id"))
    variety_id: Mapped[str] = mapped_column(ForeignKey("apple_varieties.id"))
    grade_id: Mapped[str] = mapped_column(ForeignKey("apple_grades.id"))
    price_fen: Mapped[int] = mapped_column(Integer)
    quote_date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    audit_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    expires_at: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    __table_args__ = (Index("ix_quote_stats", "county_id", "township_id", "village_id", "quote_date", "audit_status"),)

class QuoteAuditLog(Base):
    __tablename__ = "quote_audit_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    quote_id: Mapped[str] = mapped_column(ForeignKey("apple_quotes.id"), index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    old_status: Mapped[str] = mapped_column(String(20))
    new_status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class AdminActionLog(Base):
    __tablename__ = "admin_action_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(80))
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class SystemSetting(Base):
    __tablename__ = "system_settings"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(String(1000))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

class StatisticsSnapshot(Base):
    __tablename__ = "statistics_snapshots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    filters_json: Mapped[str] = mapped_column(Text)
    result_json: Mapped[str] = mapped_column(Text)

class DiscussionThread(Base):
    __tablename__ = "discussion_threads"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    township_id: Mapped[str | None] = mapped_column(ForeignKey("townships.id"), nullable=True, index=True)
    variety_id: Mapped[str | None] = mapped_column(ForeignKey("apple_varieties.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="visible", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

class DiscussionReply(Base):
    __tablename__ = "discussion_replies"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    thread_id: Mapped[str] = mapped_column(ForeignKey("discussion_threads.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="visible", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
