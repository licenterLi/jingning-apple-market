from collections import defaultdict
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import Quote
from app.core.security import market_today

ELIGIBLE = {"approved", "flagged"}

def trimmed_mean_fen(values: list[int]) -> int | None:
    """Trim one low and high observation; return rounded integer fen, or None below 3."""
    if len(values) < 3:
        return None
    ordered = sorted(values)[1:-1]
    # Integer-only half-up rounding, avoiding binary floating point.
    return (sum(ordered) * 2 + len(ordered)) // (2 * len(ordered))

def filtered_quotes(db: Session, start_date: date, end_date: date, transaction_type_id: str | None = None,
                    variety_id: str | None = None, grade_id: str | None = None,
                    township_id: str | None = None, village_id: str | None = None) -> list[Quote]:
    stmt = select(Quote).where(Quote.audit_status.in_(ELIGIBLE), Quote.expires_at >= market_today(),
                               Quote.quote_date >= start_date, Quote.quote_date <= end_date)
    if transaction_type_id: stmt = stmt.where(Quote.transaction_type_id == transaction_type_id)
    if variety_id: stmt = stmt.where(Quote.variety_id == variety_id)
    if grade_id: stmt = stmt.where(Quote.grade_id == grade_id)
    if township_id: stmt = stmt.where(Quote.township_id == township_id)
    if village_id: stmt = stmt.where(Quote.village_id == village_id)
    return list(db.scalars(stmt.order_by(Quote.created_at.desc())))

def deduplicate_quotes(rows: list[Quote], aggregation: str = "county") -> list[Quote]:
    latest: dict[tuple, Quote] = {}
    # Same user contributes only their latest quote in each full filter/window subgroup.
    for q in rows:
        if aggregation == "village" and q.village_id is None:
            continue
        area = (q.county_id,) if aggregation == "county" else ((q.county_id, q.township_id) if aggregation == "township" else (q.county_id, q.township_id, q.village_id))
        key = (q.user_id, *area, q.transaction_type_id, q.variety_id, q.grade_id)
        latest.setdefault(key, q)
    return list(latest.values())

def eligible_quotes(db: Session, start_date: date, end_date: date, transaction_type_id: str | None = None,
                    variety_id: str | None = None, grade_id: str | None = None,
                    township_id: str | None = None, village_id: str | None = None,
                    aggregation: str = "county") -> list[Quote]:
    rows=filtered_quotes(db,start_date,end_date,transaction_type_id,variety_id,grade_id,township_id,village_id)
    return deduplicate_quotes(rows,aggregation)

def summarize(quotes: list[Quote], raw_count: int | None = None) -> dict:
    prices = [q.price_fen for q in quotes]
    return {"quote_count": len(quotes) if raw_count is None else raw_count,
            "effective_quote_count": len(quotes), "reference_price_fen": trimmed_mean_fen(prices),
            "min_price_fen": min(prices) if prices else None, "max_price_fen": max(prices) if prices else None,
            "start_date": min((q.quote_date for q in quotes), default=None),
            "end_date": max((q.quote_date for q in quotes), default=None)}

def grouped_values(quotes: list[Quote], key_name: str, raw_quotes: list[Quote] | None = None) -> list[dict]:
    groups: dict[str, list[Quote]] = defaultdict(list)
    for quote in quotes:
        key = getattr(quote, key_name)
        if key is not None: groups[key].append(quote)
    raw_groups: dict[str, list[Quote]] = defaultdict(list)
    for quote in raw_quotes if raw_quotes is not None else quotes:
        key = getattr(quote, key_name)
        if key is not None: raw_groups[key].append(quote)
    return [{"id": key, **summarize(items, len(raw_groups[key]))} for key, items in groups.items()]
