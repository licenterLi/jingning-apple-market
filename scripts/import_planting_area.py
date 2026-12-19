"""Import verified apple orchard area (苹果园面积) per township.

Source file: data/township_planting_area.csv
Columns: township_name,planting_area_mu,source_name,source_year

Values come from 《静宁统计年鉴—2019》“果园变动及生产情况—苹果园面积”，
which reports year-end standing orchard area for 2018. Update the CSV when a
newer verified table is available, then re-run this script.

Usage (from backend/):
    python ..\\scripts\\import_planting_area.py
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT / "backend")

from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.entities import Township

CSV_PATH = ROOT / "data" / "township_planting_area.csv"


def main() -> None:
    with CSV_PATH.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        print(f"no rows in {CSV_PATH}")
        raise SystemExit(1)
    updated, missing = 0, []
    with SessionLocal() as db:
        townships = {t.name: t for t in db.scalars(select(Township))}
        for row in rows:
            name = (row.get("township_name") or "").strip()
            raw = (row.get("planting_area_mu") or "").strip()
            township = townships.get(name)
            if township is None:
                missing.append(name)
                continue
            township.planting_area_mu = float(raw) if raw else None
            updated += 1
        db.commit()
    total = sum(float((row.get("planting_area_mu") or 0) or 0) for row in rows)
    print(f"updated {updated} townships; total {total:.2f} mu")
    if missing:
        print("not found in database:", ", ".join(missing))


if __name__ == "__main__":
    main()
