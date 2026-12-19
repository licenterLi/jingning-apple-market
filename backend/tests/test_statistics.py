from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.session import Base
from app.models.entities import County, Township, Village, User, TransactionType, AppleVariety, AppleGrade, Quote
from app.services.statistics import trimmed_mean_fen, eligible_quotes, filtered_quotes, deduplicate_quotes, summarize

def test_trimmed_mean_edges_and_integer_rounding():
    assert trimmed_mean_fen([]) is None
    assert trimmed_mean_fen([350]) is None
    assert trimmed_mean_fen([320, 330]) is None
    assert trimmed_mean_fen([320, 330, 340]) == 330
    assert trimmed_mean_fen([320, 330, 340, 350, 380]) == 340
    assert trimmed_mean_fen([100, 100, 101]) == 100
    assert trimmed_mean_fen([100, 101, 102, 103]) == 102
    assert trimmed_mean_fen([100, 100, 200, 300, 300]) == 200  # Trim only one tied high and low observation.

def test_status_expiry_filters_and_per_area_user_dedup():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine, expire_on_commit=False)
    with Session() as db:
        county = County(code="JINGNING", name="静宁县", status="verified")
        db.add(county); db.flush()
        town1 = Township(county_id=county.id,name="待核验乡镇",status="verified")
        town2 = Township(county_id=county.id,name="另一乡镇",status="verified")
        db.add_all([town1,town2]); db.flush()
        village = Village(township_id=town1.id,name="待核验村",status="verified")
        kind = TransactionType(name="测试交易方式")
        variety = AppleVariety(name="测试品种")
        grade = AppleGrade(name="测试等级")
        db.add_all([village,kind,variety,grade]); db.flush()
        today = date.today()
        def user():
            u=User(phone_hash=uuid4().hex*2,phone_masked="138****0000");db.add(u);db.flush();return u
        def quote(price, status, owner=None, town=town1, village_id=None, days_old=0, expires=3, created=None):
            owner=owner or user()
            return Quote(user_id=owner.id,county_id=county.id,township_id=town.id,village_id=village_id,
                transaction_type_id=kind.id,variety_id=variety.id,grade_id=grade.id,price_fen=price,
                quote_date=today-timedelta(days=days_old),expires_at=today+timedelta(days=expires),audit_status=status,
                created_at=created or datetime.now(timezone.utc))
        repeat_user=user()
        db.add_all([quote(320,"approved"), quote(340,"flagged"), quote(999,"suspended"),
                    quote(1000,"pending"), quote(2000,"approved",days_old=40,expires=-1),
                    quote(330,"approved",owner=repeat_user,created=datetime.now(timezone.utc)-timedelta(minutes=1)),
                    quote(360,"approved",owner=repeat_user)])
        db.commit()
        raw=db.query(Quote).filter(Quote.audit_status.in_(["approved","flagged"]),Quote.expires_at>=today,Quote.quote_date>=today-timedelta(days=7)).all()
        rows=eligible_quotes(db,today-timedelta(days=7),today)
        assert len(raw)==4  # Rejected statuses and expired records are excluded before deduplication.
        assert len(rows)==3  # One contributor contributes their latest matching county quote.
        assert summarize(rows,raw_count=len(raw))["reference_price_fen"]==340
        assert summarize(rows,raw_count=len(raw))["quote_count"]==4
        assert [q.price_fen for q in rows].count(360)==1
    Base.metadata.drop_all(engine)

def test_area_level_dedup_and_filter_dimensions():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine);Session=sessionmaker(engine,expire_on_commit=False)
    with Session() as db:
        county=County(code="JINGNING",name="静宁县",status="verified");db.add(county);db.flush()
        town_a=Township(county_id=county.id,name="甲乡",status="verified");town_b=Township(county_id=county.id,name="乙镇",status="verified")
        db.add_all([town_a,town_b]);db.flush()
        village=Village(township_id=town_a.id,name="甲村",status="verified");db.add(village);db.flush()
        trade=TransactionType(name="方式 A");other_trade=TransactionType(name="方式 B")
        variety=AppleVariety(name="富士");other_variety=AppleVariety(name="秦冠")
        grade=AppleGrade(name="一级");other_grade=AppleGrade(name="统货")
        contributor=User(phone_hash="c"*64,phone_masked="138****0000")
        contributor2=User(phone_hash="d"*64,phone_masked="139****0000")
        db.add_all([trade,other_trade,variety,other_variety,grade,other_grade,contributor,contributor2]);db.flush()
        today=date.today()
        def add(owner,town,price,kind=trade,apple=variety,quality=grade,day=0,village_id=None,status="approved",expire=10):
            db.add(Quote(user_id=owner.id,county_id=county.id,township_id=town.id,village_id=village_id,
                transaction_type_id=kind.id,variety_id=apple.id,grade_id=quality.id,price_fen=price,
                quote_date=today-timedelta(days=day),expires_at=today+timedelta(days=expire),audit_status=status))
        # Same participant in two townships counts once at county level and once per township.
        add(contributor,town_a,320,village_id=village.id,day=1)
        add(contributor,town_b,350,day=0)
        add(contributor2,town_a,330,day=0)
        add(contributor2,town_a,900,kind=other_trade)
        add(contributor2,town_a,910,apple=other_variety)
        add(contributor2,town_a,920,quality=other_grade)
        add(contributor2,town_a,930,day=8)
        db.commit()
        start,end=today-timedelta(days=6),today
        raw=filtered_quotes(db,start,end,transaction_type_id=trade.id,variety_id=variety.id,grade_id=grade.id)
        assert len(raw)==3
        county_rows=deduplicate_quotes(raw,"county")
        town_rows=deduplicate_quotes(raw,"township")
        village_rows=deduplicate_quotes(raw,"village")
        assert len(county_rows)==2
        assert len(town_rows)==3  # Two towns plus a second user in town A.
        assert len(village_rows)==1  # Village-level stats exclude quotes without village_id.
        assert {q.village_id for q in village_rows}=={village.id}
        assert summarize(county_rows)["reference_price_fen"] is None  # County has only two effective samples.
    Base.metadata.drop_all(engine)
