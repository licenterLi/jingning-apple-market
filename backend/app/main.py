from contextlib import asynccontextmanager
from datetime import date
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.session import Base, engine, SessionLocal
from app.models import entities  # register ORM metadata
from app.models.entities import County, AppleVariety, AppleGrade, Township
from app.api.v1.router import router
from sqlalchemy import select

@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.app_env == "production":
        if len(settings.jwt_secret) < 32 or settings.jwt_secret == "development-only-change-before-deploy-please":
            raise RuntimeError("Production requires a unique JWT_SECRET with at least 32 characters")
        if "*" in settings.frontend_origins or any("localhost" in x for x in settings.frontend_origins.split(",")):
            raise RuntimeError("Production FRONTEND_ORIGINS must list only the deployed HTTPS frontend origin")
        if not settings.database_url.startswith(("postgresql+psycopg://", "postgresql://")):
            raise RuntimeError("Production requires PostgreSQL with PostGIS; SQLite is only for development")
    # Convenient local SQLite bootstrap. Production uses Alembic migrations before startup.
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            county = db.scalar(select(County).where(County.code == "620826"))
            county_source = db.scalar(select(entities.AdministrativeSource).where(
                entities.AdministrativeSource.source_url == "https://www.gsjn.gov.cn/zjjn/xzqh/art/2025/art_0a93f4318cd04037b8574c9014b0ef64.html"))
            if county_source is None:
                county_source = entities.AdministrativeSource(
                    source_name="Jingning Civil Affairs Bureau: Administrative Divisions (2024 status)",
                    source_url="https://www.gsjn.gov.cn/zjjn/xzqh/art/2025/art_0a93f4318cd04037b8574c9014b0ef64.html",
                    publication_date=date(2026, 5, 8),
                    verification_status="verified", notes="County government page lists 17 towns and 7 townships as of 2024.")
                db.add(county_source)
                db.flush()
            elif county_source.source_name != "Jingning Civil Affairs Bureau: Administrative Divisions (2024 status)":
                county_source.source_name = "Jingning Civil Affairs Bureau: Administrative Divisions (2024 status)"
            if not county:
                legacy = db.scalar(select(County).where(County.code == "JINGNING"))
                if legacy:
                    legacy.code = "620826"
                    legacy.name, legacy.status = "静宁县", "verified"
                    county = legacy
                else:
                    county = County(code="620826", name="静宁县", status="verified")
                    db.add(county)
                    db.flush()
            county.source_id = county_source.id
            if not db.scalar(select(entities.AdministrativeSource).where(
                    entities.AdministrativeSource.source_url == "https://www.xzqh.org/html/show/gs/38220.html")):
                db.add(entities.AdministrativeSource(
                    source_name="XZQH.org: Jingning statistical division codes (2019 compilation; historical, not current official register)",
                    source_url="https://www.xzqh.org/html/show/gs/38220.html",
                    publication_date=date(2019, 1, 1), verification_status="pending",
                    notes="Historical 2019 statistical codes; requires reconciliation against current county list before public use."))
            for extra in db.scalars(select(County).where(County.name == "静宁县", County.id != county.id)):
                for town in db.scalars(select(Township).where(Township.county_id == extra.id)):
                    town.county_id = county.id
                db.delete(extra)
            for name in ["红富士", "秦冠", "嘎啦", "其他"]:
                if not db.scalar(select(AppleVariety).where(AppleVariety.name == name)): db.add(AppleVariety(name=name))
            for name in ["特级果", "一级果", "二级果", "三级果", "统货"]:
                if not db.scalar(select(AppleGrade).where(AppleGrade.name == name)): db.add(AppleGrade(name=name))
            db.commit()
    yield

docs_url = "/docs" if settings.app_env != "production" else None
openapi_url = "/openapi.json" if settings.app_env != "production" else None
app = FastAPI(title="静宁苹果行情 API", version="2.0.0", description="真实用户报价、审核与可追溯行情统计 API", lifespan=lifespan, docs_url=docs_url, openapi_url=openapi_url)
origins = [origin.strip() for origin in settings.frontend_origins.split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["GET","POST","PATCH","DELETE"], allow_headers=["Authorization","Content-Type"])
app.include_router(router, prefix="/api/v1")
