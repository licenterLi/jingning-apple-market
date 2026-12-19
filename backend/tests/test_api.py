from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.session import Base, get_db
from app.main import app
from app.models.entities import County, Township, User, TransactionType, AppleVariety, AppleGrade, Quote

def test_public_empty_states_and_admin_protection(tmp_path):
    engine=create_engine(f"sqlite:///{tmp_path / 'api.db'}")
    Base.metadata.create_all(engine)
    Session=sessionmaker(engine,expire_on_commit=False)
    with Session() as db:
        county=County(code="JINGNING",name="静宁县",status="verified")
        db.add(county); db.flush()
        town=Township(county_id=county.id,name="尚未核验乡镇",status="pending")
        db.add(town); db.commit()
    def override_db():
        with Session() as db: yield db
    app.dependency_overrides[get_db]=override_db
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/areas/townships").json()==[]
            assert client.get("/api/v1/areas/geojson").json()["features"]==[]
            assert client.get("/api/v1/statistics/county").json()["reference_price_fen"] is None
            assert client.get("/api/v1/admin/quotes").status_code==401
            assert client.post("/api/v1/quotes",json={}).status_code==401
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)

def test_statistics_trim_outlier_and_include_flagged(tmp_path):
    engine=create_engine(f"sqlite:///{tmp_path / 'stats.db'}")
    Base.metadata.create_all(engine); Session=sessionmaker(engine,expire_on_commit=False)
    with Session() as db:
        county=County(code="JINGNING",name="静宁县",status="verified");db.add(county);db.flush()
        town=Township(county_id=county.id,name="测试乡镇",status="verified");db.add(town);db.flush()
        kind=TransactionType(name="测试交易");variety=AppleVariety(name="红富士");grade=AppleGrade(name="一级果")
        db.add_all([kind,variety,grade]);db.flush()
        for i,price in enumerate([320,330,340,350,380]):
            user=User(phone_hash=f"{i:064d}",phone_masked="138****0000");db.add(user);db.flush()
            db.add(Quote(user_id=user.id,county_id=county.id,township_id=town.id,transaction_type_id=kind.id,
                variety_id=variety.id,grade_id=grade.id,price_fen=price,quote_date=date.today(),
                expires_at=date.today()+timedelta(days=4),audit_status="flagged" if i==0 else "approved"))
        db.commit()
    def override_db():
        with Session() as db: yield db
    app.dependency_overrides[get_db]=override_db
    try:
        with TestClient(app) as client:
            result=client.get("/api/v1/statistics/county",params={"start_date":date.today().isoformat(),"end_date":date.today().isoformat()}).json()
            assert result["quote_count"]==5
            assert result["reference_price_fen"]==340
            assert result["min_price_fen"]==320 and result["max_price_fen"]==380
    finally:
        app.dependency_overrides.clear();Base.metadata.drop_all(engine)
