"""Seed explicitly labeled synthetic quotes for local UI demos; safe to rerun."""
import os, random, sys
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend')); os.chdir(ROOT/'backend')
from sqlalchemy import select, delete
from app.core.security import market_today
from app.db.session import SessionLocal
from app.models.entities import County, Township, TransactionType, AppleVariety, AppleGrade, User, Quote

MARKER='DEMO_ONLY: \u3010\u6f14\u793a\u6570\u636e\xb7\u975e\u771f\u5b9e\u62a5\u4ef7\u3011'
SOURCE_NOTE='合成样例，仅供功能预览；参考公开行情报道中的静宁70#起步统货3.5–4.0元/斤区间，非实际成交。'
rng=random.Random(20261212)
with SessionLocal() as db:
    county=db.scalar(select(County).where(County.code=='620826'))
    towns=list(db.scalars(select(Township).where(Township.status=='verified').order_by(Township.name)))
    assert county and len(towns)==24, 'expected seeded Jingning county and 24 verified townships'
    varieties=list(db.scalars(select(AppleVariety).where(AppleVariety.is_active.is_(True))))
    grades=list(db.scalars(select(AppleGrade).where(AppleGrade.is_active.is_(True))))
    assert varieties and grades, 'configure varieties and grades before seeding demo quotes'
    transaction=db.scalar(select(TransactionType).where(TransactionType.name=='产地收购'))
    if transaction is None:
        transaction=TransactionType(name='产地收购',is_active=True); db.add(transaction); db.flush()
    else: transaction.is_active=True

    # Remove prior demo rows and keep the local demo-only identities reusable.
    users=list(db.scalars(select(User).where(User.username.like('demo-market-%')).order_by(User.username)))
    db.execute(delete(Quote).where(Quote.user_id.in_(select(User.id).where(User.username.like('demo-market-%')))))
    while len(users)<100:
        user=User(username=f'demo-market-{len(users)+1:03d}',password_hash=None,phone_hash=None,phone_masked='演示账号（不可登录）',is_active=False)
        db.add(user); users.append(user)
    db.flush()

    today=market_today()
    rows=[]
    # 1000 records over the latest seven days, spread across all townships, users,
    # active varieties and grades. All are approved only to exercise the demo UI.
    for i in range(1000):
        town=towns[i%len(towns)]
        user=users[(i*37 + i//24)%100]
        variety=varieties[(i*7 + i//24)%len(varieties)]
        grade=grades[(i*11 + i//17)%len(grades)]
        day=today-timedelta(days=(i*5+i//24)%7)
        # Synthetic fen prices near the reported 350–400 fen base, with grade/variety noise.
        price=max(180,min(620,370+rng.randint(-45,45)+(len(varieties)-1-varieties.index(variety))*7+(len(grades)-1-grades.index(grade))*4))
        rows.append(Quote(user_id=user.id,county_id=county.id,township_id=town.id,village_id=None,
            transaction_type_id=transaction.id,variety_id=variety.id,grade_id=grade.id,price_fen=price,
            quote_date=day,description=f'{MARKER}{SOURCE_NOTE}',audit_status='approved',expires_at=today+timedelta(days=30)))
    db.add_all(rows); db.commit()
    print(f'Seeded {len(rows)} synthetic demo quotes across {len(towns)} townships; all demo identities are disabled.')
