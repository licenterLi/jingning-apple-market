import csv, io, json, logging, secrets
from datetime import date, datetime, timedelta, timezone
import math
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.api.deps import admin_user, current_user
from app.core.config import settings
from app.core.security import hash_password, verify_password, make_token
from app.core.security import market_today
from app.db.session import get_db
from app.models.entities import (AdminActionLog, AppleGrade, AppleVariety, AdministrativeChange, AdministrativeSource, County, Quote, QuoteAuditLog,
    DiscussionReply, DiscussionThread, SessionToken, SystemSetting, Township, TransactionType, User, UserRole, VerificationCode, Village, now)
from app.schemas.api import Credentials, AreaImportRow, OptionCreate, OptionUpdate, QuoteCreate, ReplyCreate, ReviewAction, SourceAttestation, ThreadCreate
from app.services.statistics import filtered_quotes, deduplicate_quotes, summarize, grouped_values
from app.services.content_filter import find_blocked_terms

log = logging.getLogger("jingning.auth")
router = APIRouter()

@router.get("/health")
def health(): return {"status": "ok", "service": "jingning-apple-market-api"}

@router.get("/areas/counties")
def counties(db: Session = Depends(get_db)):
    return [{"id": a.id, "code": a.code, "name": a.name} for a in db.scalars(select(County).where(County.status == "verified"))]

@router.get("/areas/townships")
def townships(county_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Township).where(Township.status == "verified")
    if county_id: stmt = stmt.where(Township.county_id == county_id)
    return [{"id": a.id, "county_id": a.county_id, "code": a.code, "name": a.name, "type": a.type,
             "planting_area_mu": a.planting_area_mu} for a in db.scalars(stmt.order_by(Township.name))]

@router.get("/areas/villages")
def villages(township_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Village).where(Village.status == "verified")
    if township_id: stmt = stmt.where(Village.township_id == township_id)
    return [{"id": a.id, "township_id": a.township_id, "code": a.code, "name": a.name} for a in db.scalars(stmt.order_by(Village.name))]

@router.get("/areas/townships/{township_id}/villages")
def township_villages(township_id: str, db: Session = Depends(get_db)):
    return villages(township_id, db)

@router.get("/areas/villages/{village_id}")
def village_detail(village_id: str, db: Session = Depends(get_db)):
    v = db.get(Village, village_id)
    if not v or v.status != "verified": raise HTTPException(404, "未找到已核验行政村")
    return {"id": v.id, "township_id": v.township_id, "name": v.name, "longitude": v.longitude, "latitude": v.latitude}

@router.get("/areas/geojson")
def areas_geojson(level: str = Query("townships", pattern="^(county|townships|villages)$"), db: Session = Depends(get_db)):
    if level == "county": rows = db.scalars(select(County).where(County.status == "verified"))
    elif level == "townships": rows = db.scalars(select(Township).where(Township.status == "verified"))
    else: rows = db.scalars(select(Village).where(Village.status == "verified"))
    features = []
    for area in rows:
        raw = getattr(area, "geometry_json", None)
        if raw:
            try: geometry = json.loads(raw)
            except ValueError: continue
            features.append({"type":"Feature", "id":area.id, "properties":{"id":area.id,"name":area.name}, "geometry":geometry})
        elif level=="villages" and isinstance(area,Village) and area.longitude is not None and area.latitude is not None:
            features.append({"type":"Feature","id":area.id,"properties":{"id":area.id,"name":area.name},
                "geometry":{"type":"Point","coordinates":[area.longitude,area.latitude]}})
    return {"type":"FeatureCollection","features":features}

@router.get("/options")
def options(db: Session = Depends(get_db)):
    return {"transaction_types": [{"id": x.id, "name": x.name} for x in db.scalars(select(TransactionType).where(TransactionType.is_active.is_(True)))],
            "varieties": [{"id": x.id, "name": x.name} for x in db.scalars(select(AppleVariety).where(AppleVariety.is_active.is_(True)))],
            "grades": [{"id": x.id, "name": x.name} for x in db.scalars(select(AppleGrade).where(AppleGrade.is_active.is_(True)))]}

@router.get("/admin/options")
def all_options(_admin: User = Depends(admin_user),db: Session = Depends(get_db)):
    return {"transaction_types":[{"id":x.id,"name":x.name,"is_active":x.is_active} for x in db.scalars(select(TransactionType))],
            "varieties":[{"id":x.id,"name":x.name,"is_active":x.is_active} for x in db.scalars(select(AppleVariety))],
            "grades":[{"id":x.id,"name":x.name,"is_active":x.is_active} for x in db.scalars(select(AppleGrade))]}

@router.post("/admin/options/{kind}", status_code=201)
def create_option(kind: str, body: OptionCreate, _admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    model = {"transaction-types":TransactionType,"varieties":AppleVariety,"grades":AppleGrade}.get(kind)
    if not model: raise HTTPException(404, "配置类型不存在")
    name,reason=body.name,body.reason
    if not 1 <= len(name) <= 80: raise HTTPException(422, "名称长度须为 1–80 个字符")
    if db.scalar(select(model).where(model.name == name)): raise HTTPException(409, "配置名称已存在")
    item=model(name=name,is_active=True);db.add(item);db.flush();db.add(AdminActionLog(actor_id=_admin.id,action="create",entity_type=kind,entity_id=item.id,reason=reason));db.commit();db.refresh(item)
    return {"id":item.id,"name":item.name,"is_active":item.is_active}

@router.patch("/admin/options/{kind}/{option_id}")
def update_option(kind: str, option_id: str, body: OptionUpdate, _admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    model = {"transaction-types":TransactionType,"varieties":AppleVariety,"grades":AppleGrade}.get(kind)
    if not model: raise HTTPException(404, "配置类型不存在")
    item=db.get(model,option_id)
    if not item: raise HTTPException(404,"配置不存在")
    reason=body.reason
    if body.name is not None:
        name=body.name
        other=db.scalar(select(model).where(model.name==name,model.id!=option_id))
        if other: raise HTTPException(409,"配置名称已存在")
        item.name=name
    if body.is_active is not None:item.is_active=body.is_active
    db.add(AdminActionLog(actor_id=_admin.id,action="update",entity_type=kind,entity_id=item.id,reason=reason));db.commit();return {"id":item.id,"name":item.name,"is_active":item.is_active}

@router.post("/auth/register", status_code=201)
def register(body: Credentials, db: Session = Depends(get_db)):
    username = body.username.strip().lower()
    if db.scalar(select(User).where(User.username == username)):
        raise HTTPException(409, "账号已存在")
    user = User(username=username, password_hash=hash_password(body.password), phone_hash=None, phone_masked=None)
    db.add(user); db.flush(); db.add(UserRole(user_id=user.id, role="user")); db.commit()
    return {"message": "注册成功，请登录"}

@router.post("/auth/login")
def login(body: Credentials, db: Session = Depends(get_db)):
    username = body.username.strip().lower()
    user = db.scalar(select(User).where(User.username == username))
    if not user or not user.is_active or not user.password_hash or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "账号或密码错误")
    role = "admin" if db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role == "admin")) else "user"
    jti = str(uuid4()); token, expires = make_token(user.id, jti, role)
    db.add(SessionToken(user_id=user.id, token_jti=jti, expires_at=expires)); db.commit()
    return {"access_token": token, "token_type": "bearer", "expires_at": expires.isoformat(), "role": role}

@router.get("/auth/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    role = "admin" if db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role == "admin")) else "user"
    return {"username": user.username, "role": role}

@router.post("/auth/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Revoke every active session for the caller. The current token is validated by the dependency.
    for session in db.scalars(select(SessionToken).where(SessionToken.user_id == user.id, SessionToken.revoked.is_(False))): session.revoked = True
    db.commit(); return {"message": "已退出登录"}

def check_quote_refs(body: QuoteCreate, db: Session):
    county = db.get(County, body.county_id); town = db.get(Township, body.township_id)
    if not county or county.status != "verified": raise HTTPException(422, "县级行政区不存在或未核验")
    if not town or town.status != "verified" or town.county_id != county.id: raise HTTPException(422, "乡镇不存在、未核验或归属错误")
    if body.village_id:
        village = db.get(Village, body.village_id)
        if not village or village.status != "verified" or village.township_id != town.id: raise HTTPException(422, "行政村不存在、未核验或归属错误")
    for model, key, label in [(TransactionType, body.transaction_type_id, "交易方式"), (AppleVariety, body.variety_id, "品种"), (AppleGrade, body.grade_id, "等级")]:
        item = db.get(model, key)
        if not item or not item.is_active: raise HTTPException(422, f"{label}无效或已停用")

@router.post("/quotes", status_code=201)
def submit_quote(body: QuoteCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    today = market_today()
    if body.quote_date > today or body.quote_date < today - timedelta(days=30): raise HTTPException(422, "报价日期须在最近30天内")
    check_quote_refs(body, db)
    recent_count = db.scalar(select(func.count(Quote.id)).where(Quote.user_id == user.id, Quote.created_at >= datetime.now(timezone.utc) - timedelta(hours=1))) or 0
    if recent_count >= 10: raise HTTPException(429, "报价提交过于频繁，请稍后再试")
    duplicate = db.scalar(select(Quote).where(Quote.user_id == user.id, Quote.township_id == body.township_id,
        Quote.village_id == body.village_id, Quote.transaction_type_id == body.transaction_type_id,
        Quote.variety_id == body.variety_id, Quote.grade_id == body.grade_id, Quote.quote_date == body.quote_date,
        Quote.audit_status.not_in(["rejected"])))
    if duplicate: raise HTTPException(409, "你已提交同一地区、日期和规格的报价")
    quote = Quote(**body.model_dump(), user_id=user.id, audit_status="pending", expires_at=today + timedelta(days=settings.quote_expiry_days))
    db.add(quote); db.commit(); db.refresh(quote)
    return {"id": quote.id, "audit_status": quote.audit_status, "message": "报价已提交，审核通过后参与统计"}

def quote_public(q: Quote, db: Session):
    town = db.get(Township, q.township_id); village = db.get(Village, q.village_id) if q.village_id else None
    variety = db.get(AppleVariety, q.variety_id); grade = db.get(AppleGrade, q.grade_id); ttype = db.get(TransactionType, q.transaction_type_id)
    return {"id": q.id, "township_id": q.township_id, "township_name": town.name if town else None,
            "village_id": q.village_id, "village_name": village.name if village else None,
            "transaction_type_id": q.transaction_type_id, "transaction_type_name": ttype.name if ttype else None,
            "variety_id": q.variety_id, "variety_name": variety.name if variety else None,
            "grade_id": q.grade_id, "grade_name": grade.name if grade else None,
            "price_fen": q.price_fen, "quote_date": q.quote_date, "audit_status": q.audit_status, "description": q.description}

@router.get("/quotes")
def list_quotes(township_id: str | None = None, village_id: str | None = None, transaction_type_id: str | None = None,
                variety_id: str | None = None, grade_id: str | None = None, start_date: date | None = None,
                end_date: date | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    stmt = select(Quote).where(Quote.audit_status.in_(["approved", "flagged"]), Quote.expires_at >= date.today())
    for col, val in [(Quote.township_id,township_id),(Quote.village_id,village_id),(Quote.transaction_type_id,transaction_type_id),(Quote.variety_id,variety_id),(Quote.grade_id,grade_id)]:
        if val: stmt = stmt.where(col == val)
    if start_date: stmt = stmt.where(Quote.quote_date >= start_date)
    if end_date: stmt = stmt.where(Quote.quote_date <= end_date)
    rows = db.scalars(stmt.order_by(Quote.quote_date.desc()).offset(offset).limit(limit))
    return [quote_public(q, db) for q in rows]

@router.get("/quotes/{quote_id}")
def quote_detail(quote_id: str, db: Session = Depends(get_db)):
    q = db.get(Quote, quote_id)
    if not q or q.audit_status not in {"approved", "flagged"}: raise HTTPException(404, "未找到公开报价")
    return quote_public(q, db)

@router.get("/users/me/quotes")
def my_quotes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [quote_public(q, db) for q in db.scalars(select(Quote).where(Quote.user_id == user.id).order_by(Quote.created_at.desc()))]

def _content_ok(*texts: str | None) -> bool:
    hits = find_blocked_terms(*texts)
    if hits:
        log.info("discussion content blocked: %s", ",".join(hits))
    return not hits

def mask_author(username: str | None) -> str:
    if not username: return "匿名用户"
    if len(username) <= 2: return username[:1] + "***"
    return username[:3] + "***"

def thread_public(t: DiscussionThread, db: Session):
    author = db.get(User, t.user_id)
    town = db.get(Township, t.township_id) if t.township_id else None
    variety = db.get(AppleVariety, t.variety_id) if t.variety_id else None
    reply_count = db.scalar(select(func.count()).select_from(DiscussionReply).where(DiscussionReply.thread_id == t.id, DiscussionReply.status == "visible")) or 0
    last_reply = db.scalar(select(func.max(DiscussionReply.created_at)).where(DiscussionReply.thread_id == t.id, DiscussionReply.status == "visible"))
    return {"id": t.id, "title": t.title, "body": t.body, "author": mask_author(author.username if author else None),
            "township_id": t.township_id, "township_name": town.name if town else None,
            "variety_id": t.variety_id, "variety_name": variety.name if variety else None,
            "reply_count": reply_count, "created_at": t.created_at,
            "last_active_at": last_reply or t.created_at, "status": t.status}

@router.get("/discussions")
def list_discussions(township_id: str | None = None, variety_id: str | None = None,
                     limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    stmt = select(DiscussionThread).where(DiscussionThread.status == "visible")
    if township_id: stmt = stmt.where(DiscussionThread.township_id == township_id)
    if variety_id: stmt = stmt.where(DiscussionThread.variety_id == variety_id)
    rows = list(db.scalars(stmt.order_by(DiscussionThread.created_at.desc()).offset(offset).limit(limit)))
    return [thread_public(t, db) for t in rows]

@router.post("/discussions", status_code=201)
def create_discussion(body: ThreadCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not _content_ok(body.title, body.body): raise HTTPException(422, "内容包含辱骂或不当用语，请修改后再发布。")
    if body.township_id and not db.scalar(select(Township).where(Township.id == body.township_id, Township.status == "verified")):
        raise HTTPException(422, "乡镇不存在或未核验")
    if body.variety_id and not db.scalar(select(AppleVariety).where(AppleVariety.id == body.variety_id, AppleVariety.is_active.is_(True))):
        raise HTTPException(422, "苹果品种无效")
    thread = DiscussionThread(user_id=user.id, township_id=body.township_id or None, variety_id=body.variety_id or None,
                              title=body.title, body=body.body, status="visible")
    db.add(thread); db.commit(); db.refresh(thread)
    return thread_public(thread, db)

@router.get("/discussions/{thread_id}")
def discussion_detail(thread_id: str, db: Session = Depends(get_db)):
    thread = db.get(DiscussionThread, thread_id)
    if not thread or thread.status != "visible": raise HTTPException(404, "讨论不存在或已下线")
    replies = []
    for r in db.scalars(select(DiscussionReply).where(DiscussionReply.thread_id == thread.id, DiscussionReply.status == "visible").order_by(DiscussionReply.created_at)):
        author = db.get(User, r.user_id)
        replies.append({"id": r.id, "author": mask_author(author.username if author else None), "body": r.body, "created_at": r.created_at})
    return {**thread_public(thread, db), "replies": replies}

@router.post("/discussions/{thread_id}/replies", status_code=201)
def create_reply(thread_id: str, body: ReplyCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    thread = db.get(DiscussionThread, thread_id)
    if not thread or thread.status != "visible": raise HTTPException(404, "讨论不存在或已下线")
    if not _content_ok(body.body): raise HTTPException(422, "回复包含辱骂或不当用语，请修改后再发布。")
    reply = DiscussionReply(thread_id=thread.id, user_id=user.id, body=body.body, status="visible")
    db.add(reply); db.commit(); db.refresh(reply)
    return {"id": reply.id, "author": mask_author(user.username), "body": reply.body, "created_at": reply.created_at}

@router.get("/admin/discussions")
def admin_list_discussions(status: str = Query("all", pattern="^(all|visible|hidden)$"),
                           limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                           admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    stmt = select(DiscussionThread)
    if status != "all": stmt = stmt.where(DiscussionThread.status == status)
    rows = list(db.scalars(stmt.order_by(DiscussionThread.created_at.desc()).offset(offset).limit(limit)))
    out = []
    for t in rows:
        item = thread_public(t, db)
        author = db.get(User, t.user_id)
        item["author_username"] = author.username if author else None
        out.append(item)
    return out

@router.post("/admin/discussions/{thread_id}/{action}")
def moderate_discussion(thread_id: str, action: str, body: ReviewAction, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    if action not in {"hide", "restore"}: raise HTTPException(404, "操作不存在")
    thread = db.get(DiscussionThread, thread_id)
    if not thread: raise HTTPException(404, "讨论不存在")
    thread.status = "visible" if action == "restore" else "hidden"
    db.add(AdminActionLog(actor_id=admin.id, action=action, entity_type="discussion", entity_id=thread.id, reason=body.reason))
    db.commit(); return {"id": thread.id, "status": thread.status}

def query_stats(db: Session, start_date: date | None, end_date: date | None, transaction_type_id: str | None,
                variety_id: str | None, grade_id: str | None, township_id: str | None, village_id: str | None,
                aggregation: str = "county"):
    today = market_today(); start = start_date or today - timedelta(days=6); end = end_date or today
    if start > end: raise HTTPException(422, "start_date 不能晚于 end_date")
    raw=filtered_quotes(db,start,end,transaction_type_id,variety_id,grade_id,township_id,village_id)
    return raw,deduplicate_quotes(raw,aggregation),start,end

def stats_params(start_date, end_date, transaction_type_id, variety_id, grade_id, township_id, village_id):
    return (start_date, end_date, transaction_type_id, variety_id, grade_id, township_id, village_id)

def statistics_endpoint(level: str, db: Session, params):
    aggregation = {"overview":"county", "county":"county", "townships":"township", "villages":"village", "trends":"county", "ranking":"village"}[level]
    raw_quotes, quotes, start, end = query_stats(db, *params, aggregation)
    if level == "overview":
        all_today = list(db.scalars(select(Quote).where(Quote.audit_status.in_(["approved","flagged"]), Quote.expires_at >= market_today(), Quote.quote_date == market_today())))
        town_raw = filtered_quotes(db, start, end, *params[2:]); town_quotes = deduplicate_quotes(town_raw, "township")
        village_raw = filtered_quotes(db, start, end, *params[2:]); village_quotes = deduplicate_quotes(village_raw, "village")
        town_groups = grouped_values(town_quotes, "township_id", town_raw); village_groups = grouped_values(village_quotes, "village_id", village_raw)
        return {"today_quote_count": len(all_today), "townships_with_prices": sum(x["reference_price_fen"] is not None for x in town_groups),
                "villages_with_prices": sum(x["reference_price_fen"] is not None for x in village_groups),
                "county_reference_price_fen": summarize(quotes,len(raw_quotes))["reference_price_fen"], **summarize(quotes,len(raw_quotes)), "start_date": start, "end_date": end}
    if level == "county": return {"level": level, **summarize(quotes,len(raw_quotes)), "start_date": start, "end_date": end}
    key = {"townships":"township_id", "villages":"village_id"}.get(level)
    if key:
        items = grouped_values(quotes, key, raw_quotes)
        if level == "townships":
            areas = dict(db.execute(select(Township.id, Township.planting_area_mu)).all())
            items = [{**item, "planting_area_mu": areas.get(item["id"])} for item in items]
        return {"level": level, "items": items, "start_date": start, "end_date": end}
    if level == "trends":
        groups = {}; raw_groups = {}
        for q in quotes: groups.setdefault(q.quote_date.isoformat(), []).append(q)
        for q in raw_quotes: raw_groups.setdefault(q.quote_date.isoformat(), []).append(q)
        return {"items": [{"date": d, **summarize(rows,len(raw_groups.get(d,[])))} for d, rows in sorted(groups.items())], "start_date": start, "end_date": end}
    if level == "ranking":
        items = sorted(grouped_values(quotes, "village_id",raw_quotes), key=lambda x: (x["reference_price_fen"] is None, -(x["reference_price_fen"] or 0)))
        return {"items": items, "start_date": start, "end_date": end}

def make_stats(level):
    def endpoint(start_date: date | None = None, end_date: date | None = None, transaction_type_id: str | None = None,
                 variety_id: str | None = None, grade_id: str | None = None, township_id: str | None = None,
                 village_id: str | None = None, db: Session = Depends(get_db)):
        return statistics_endpoint(level, db, stats_params(start_date,end_date,transaction_type_id,variety_id,grade_id,township_id,village_id))
    endpoint.__name__ = f"statistics_{level}"
    return endpoint

for path, level in [("overview","overview"),("county","county"),("townships","townships"),("villages","villages"),("trends","trends"),("ranking","ranking")]:
    router.add_api_route(f"/statistics/{path}", make_stats(level), methods=["GET"])

@router.get("/admin/quotes")
def admin_quotes(status: str | None = None, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                 _admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    stmt = select(Quote)
    if status: stmt = stmt.where(Quote.audit_status == status)
    return [{**quote_public(q, db), "user_id": q.user_id, "created_at": q.created_at} for q in db.scalars(stmt.order_by(Quote.created_at.desc()).offset(offset).limit(limit))]

def review(status):
    def endpoint(quote_id: str, body: ReviewAction, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
        quote = db.get(Quote, quote_id)
        if not quote: raise HTTPException(404, "报价不存在")
        if quote.audit_status in {"rejected", "expired"}: raise HTTPException(409, "终态报价不能再次审核")
        old = quote.audit_status; quote.audit_status = status
        db.add(QuoteAuditLog(quote_id=quote.id, actor_id=admin.id, old_status=old, new_status=status, reason=body.reason))
        db.commit(); return {"id": quote.id, "audit_status": status}
    endpoint.__name__ = f"review_{status}"
    return endpoint

for action in ("approve","flag","suspend","reject"):
    router.add_api_route(f"/admin/quotes/{{quote_id}}/{action}", review({"approve":"approved","flag":"flagged","suspend":"suspended","reject":"rejected"}[action]), methods=["POST"])

@router.get("/admin/audit-logs")
def audit_logs(limit: int = Query(100, ge=1, le=500), _admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    quote_logs=[{"id":x.id,"event":"quote_review","entity_id":x.quote_id,"actor_id":x.actor_id,"action":x.new_status,"reason":x.reason,"created_at":x.created_at} for x in db.scalars(select(QuoteAuditLog).order_by(QuoteAuditLog.created_at.desc()).limit(limit))]
    admin_logs=[{"id":x.id,"event":x.entity_type,"entity_id":x.entity_id,"actor_id":x.actor_id,"action":x.action,"reason":x.reason,"created_at":x.created_at} for x in db.scalars(select(AdminActionLog).order_by(AdminActionLog.created_at.desc()).limit(limit))]
    return sorted(quote_logs+admin_logs,key=lambda x:x["created_at"],reverse=True)[:limit]

@router.post("/admin/areas/import")
def import_areas(rows: list[AreaImportRow], admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    county = db.scalar(select(County).where(County.code == "JINGNING"))
    if not county:
        county = County(code="JINGNING", name="静宁县", status="verified"); db.add(county); db.flush()
    issues, accepted = [], 0; seen = set()
    for idx, row in enumerate(rows, 1):
        key = (row.township_name.strip(), row.village_name.strip())
        if key in seen: issues.append({"row":idx,"issue":"文件内重复的乡镇/行政村名称"}); continue
        seen.add(key)
        town = db.scalar(select(Township).where(Township.county_id == county.id, Township.name == key[0]))
        if not town:
            town = Township(county_id=county.id, code=row.township_code, name=key[0], status="pending"); db.add(town); db.flush()
        village = db.scalar(select(Village).where(Village.township_id == town.id, Village.name == key[1]))
        if village: issues.append({"row":idx,"issue":"数据库中已存在该乡镇/行政村"}); continue
        source = AdministrativeSource(source_name=row.source_name.strip(), source_url=row.source_url,
            verification_status=row.verification_status, notes=f"Admin import by {admin.id}")
        db.add(source); db.flush()
        village_status=row.verification_status if row.verification_status in {"verified","revoked"} else "pending"
        db.add(Village(township_id=town.id, code=row.village_code, name=key[1], source_id=source.id,
                       status=village_status)); accepted += 1
    if accepted:
        db.add(AdminActionLog(actor_id=admin.id,action="import",entity_type="administrative_areas",reason=f"导入 {accepted} 条行政村记录，拒绝 {len(issues)} 条"))
    db.commit()
    return {"accepted":accepted,"issues":issues,"note":"未核验记录保持 pending，不会出现在公开地图和报价选择器中"}

@router.post("/admin/areas/import-file")
async def import_area_file(file: UploadFile = File(...), admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    content = await file.read()
    if len(content)>10_000_000: raise HTTPException(413,"行政区划导入文件不能超过 10 MB")
    try:
        if file.filename.lower().endswith(".csv"):
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
            rows = [AreaImportRow(**r) for r in reader]
        elif file.filename.lower().endswith(".xlsx"):
            from openpyxl import load_workbook
            workbook=load_workbook(io.BytesIO(content),read_only=True,data_only=True)
            sheet=workbook["行政村主表"] if "行政村主表" in workbook.sheetnames else workbook.active
            headers=[str(c).strip() if c is not None else "" for c in next(sheet.iter_rows(values_only=True))]
            rows=[]
            for values in sheet.iter_rows(min_row=2,values_only=True):
                if not any(values): continue
                record=dict(zip(headers,values))
                if "verification_status" not in record and "status" in record: record["verification_status"]=record.pop("status")
                rows.append(AreaImportRow(**record))
        else: raise HTTPException(415, "仅支持 UTF-8 CSV 或 XLSX")
    except HTTPException: raise
    except Exception as exc: raise HTTPException(422, f"导入文件格式或字段有误: {exc}") from exc
    return import_areas(rows, admin, db)

@router.post("/admin/areas/import-geojson")
async def import_geojson(file: UploadFile = File(...), area_type: str = Query(..., pattern="^(county|township|village)$"),
                         coordinate_system: str = Query(...), source_name: str = Query(..., min_length=3, max_length=200),
                         source_url: str | None = Query(None, max_length=1000), _admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    if coordinate_system.upper() not in {"EPSG:4326", "WGS84"}:
        raise HTTPException(422, "仅接收已转换为 WGS84/EPSG:4326 的 GeoJSON；GCJ-02 不可直接导入")
    content=await file.read()
    if len(content)>20_000_000: raise HTTPException(413,"GeoJSON 文件不能超过 20 MB")
    try: data = json.loads(content.decode("utf-8-sig"))
    except Exception as exc: raise HTTPException(422, "GeoJSON 文件无法解析") from exc
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list): raise HTTPException(422, "文件必须是 GeoJSON FeatureCollection")
    model = {"county":County,"township":Township,"village":Village}[area_type]
    allowed_geometry = {"Point","MultiPoint","Polygon","MultiPolygon"} if area_type == "village" else {"Polygon","MultiPolygon"}
    source = AdministrativeSource(source_name=source_name, source_url=source_url, verification_status="verified", notes="Admin-attested GeoJSON; declared EPSG:4326")
    db.add(source); db.flush()
    accepted, issues, seen = 0, [], set()
    for i, feature in enumerate(data["features"], 1):
        area_id = str(feature.get("id") or feature.get("properties", {}).get("id") or "")
        if not isinstance(feature,dict): issues.append({"feature":i,"issue":"要素格式无效"}); continue
        geometry = feature.get("geometry")
        area = db.get(model, area_id) if area_id else None
        if not area or area.status != "verified": issues.append({"feature":i,"issue":"缺少已核验的稳定行政区 ID"}); continue
        if area_id in seen: issues.append({"feature":i,"issue":"文件内重复行政区 ID"}); continue
        seen.add(area_id)
        if not isinstance(geometry,dict) or geometry.get("type") not in allowed_geometry: issues.append({"feature":i,"issue":"几何类型与行政区层级不匹配"}); continue
        try:
            coords_value = geometry.get("coordinates")
            positions = []
            def collect(value):
                if isinstance(value, (list, tuple)) and len(value) >= 2 and all(isinstance(v,(int,float)) and not isinstance(v,bool) for v in value[:2]):
                    positions.append((float(value[0]),float(value[1])))
                elif isinstance(value, (list, tuple)):
                    for child in value: collect(child)
            collect(coords_value)
            if not positions or any(not math.isfinite(x) or not math.isfinite(y) or not -180 <= x <= 180 or not -90 <= y <= 90 for x,y in positions):
                issues.append({"feature":i,"issue":"坐标为空、非数值或超出 WGS84 范围"}); continue
            coords = json.dumps(geometry, ensure_ascii=False)
            area.geometry_json = coords
            area.source_id = source.id
            db.add(AdministrativeChange(area_type=area_type, area_id=area_id, change_type="geometry_import", source_id=source.id))
            if db.bind.dialect.name == "postgresql":
                table = {"county":"counties","township":"townships","village":"villages"}[area_type]
                db.execute(text(f"UPDATE {table} SET geometry = ST_SetSRID(ST_GeomFromGeoJSON(:geom),4326) WHERE id = :id"), {"geom":coords,"id":area_id})
            accepted += 1
        except Exception: issues.append({"feature":i,"issue":"几何写入失败"})
    if accepted:
        db.add(AdminActionLog(actor_id=_admin.id,action="import_geojson",entity_type=area_type,reason=f"来源：{source_name}；导入 {accepted} 个几何要素，拒绝 {len(issues)} 个"))
    db.commit()
    return {"accepted":accepted,"issues":issues,"source_id":source.id}

@router.get("/admin/areas/quality")
def area_quality(_admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Township.id, Township.name, Township.status, func.count(Village.id)).outerjoin(Village, Village.township_id == Township.id).group_by(Township.id)).all()
    missing_source = db.scalar(select(func.count(Village.id)).where(Village.source_id.is_(None))) or 0
    duplicate_names = db.execute(select(Village.name, func.count(Village.id)).group_by(Village.name).having(func.count(Village.id)>1)).all()
    return {"townships":[{"id":r[0],"name":r[1],"status":r[2],"village_count":r[3]} for r in rows],
            "villages_missing_source":missing_source,"duplicate_village_names_across_townships":[{"name":r[0],"count":r[1]} for r in duplicate_names]}

@router.get("/admin/areas")
def admin_areas(area_type: str = Query("village",pattern="^(township|village)$"),status: str | None = None,
                limit: int = Query(500,ge=1,le=2000),_admin: User = Depends(admin_user),db: Session = Depends(get_db)):
    model=Township if area_type=="township" else Village
    stmt=select(model)
    if status: stmt=stmt.where(model.status==status)
    stmt=stmt.order_by(model.name).limit(limit)
    result=[]
    for area in db.scalars(stmt):
        township=db.get(Township,area.id) if area_type=="township" else db.get(Township,area.township_id)
        source=db.get(AdministrativeSource,area.source_id) if area.source_id else None
        result.append({"id":area.id,"code":area.code,"name":area.name,"status":area.status,
            "township_id":area.id if area_type=="township" else area.township_id,
            "township_name":area.name if area_type=="township" else (township.name if township else None),
            "source_name":source.source_name if source else None})
    return result

@router.post("/admin/areas/{area_type}/{area_id}/verify")
def verify_area(area_type: str, area_id: str, body: SourceAttestation, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    model={"township":Township,"village":Village}.get(area_type)
    if not model: raise HTTPException(404,"仅乡镇或行政村可以通过此接口核验")
    area=db.get(model,area_id)
    if not area: raise HTTPException(404,"行政区不存在")
    source=AdministrativeSource(source_name=body.source_name,source_url=body.source_url,verification_status="verified",notes=body.reason)
    db.add(source);db.flush()
    old=area.status;area.status="verified";area.source_id=source.id
    db.add(AdministrativeChange(area_type=area_type,area_id=area.id,old_name=area.name,new_name=area.name,change_type="verification",source_id=source.id))
    db.add(AdminActionLog(actor_id=admin.id,action="verify",entity_type=area_type,entity_id=area.id,reason=body.reason))
    db.commit();return {"id":area.id,"status":area.status,"previous_status":old,"source_id":source.id,"reviewed_by":admin.id}
