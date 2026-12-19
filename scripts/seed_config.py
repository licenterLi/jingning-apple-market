"""Initialize documented project configuration without any market sample data."""
import sys
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
os.chdir(ROOT/"backend")
from sqlalchemy import select
from app.db.session import Base, SessionLocal, engine
from app.models import entities  # noqa: F401
from app.models.entities import AppleGrade, AppleVariety, County, Township

Base.metadata.create_all(engine)
with SessionLocal() as db:
    county = db.scalar(select(County).where(County.code == "620826"))
    if not county:
        county = db.scalar(select(County).where(County.code == "JINGNING"))
        if county:
            county.code = "620826"
        else:
            county = County(code="620826", name="静宁县", status="verified")
            db.add(county)
            db.flush()
    county.name, county.status = "静宁县", "verified"
    for extra in db.scalars(select(County).where(County.name == "静宁县", County.id != county.id)):
        for town in db.scalars(select(Township).where(Township.county_id == extra.id)):
            town.county_id = county.id
        db.delete(extra)
    for model, values in [(AppleVariety,["红富士","秦冠","嘎啦","其他"]),(AppleGrade,["特级果","一级果","二级果","三级果","统货"])]:
        for name in values:
            if not db.scalar(select(model).where(model.name == name)): db.add(model(name=name))
    db.commit()
print("Project variety/grade configuration initialized. No area or quote rows were created.")
