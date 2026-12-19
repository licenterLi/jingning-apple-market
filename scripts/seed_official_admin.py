"""Seed traceable Jingning administrative areas from public reference sources.

Township names come from the county government's current 2024 administrative
division page. Village names and 12-digit codes come from a 2019 statistical
division-code compilation and stay pending until reconciled against a current
county/township source. No market quotes or geometries are created.
"""
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT / "backend")

from sqlalchemy import select  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import entities  # noqa: E402,F401
from app.models.entities import AdministrativeSource, County, Township, Village  # noqa: E402

COUNTY_CODE = "620826"
TOWNSHIP_SOURCE = "Jingning Civil Affairs Bureau: Administrative Divisions (2024 status)"
TOWNSHIP_URL = "https://www.gsjn.gov.cn/zjjn/xzqh/art/2025/art_0a93f4318cd04037b8574c9014b0ef64.html"
VILLAGE_SOURCE = "XZQH.org: Jingning statistical division codes (2019 compilation; historical, not current official register)"
VILLAGE_URL = "https://www.xzqh.org/html/show/gs/38220.html"

# Village entries are (six-digit township suffix, 12-digit village code, name).
RAW = '''
100,200,西关
100,201,南关
100,202,新城
100,203,东关
100,204,峡门
101,200,厚岔
101,201,杨桥
101,202,下沟
101,203,贾马
101,204,梁马
101,205,李沟
101,206,张齐
101,207,武高
101,208,寨子
101,209,杨湾
101,210,马山
101,211,王咀
101,212,新胜
101,213,新华
101,214,上磨
101,215,威戎
101,216,北关
102,200,继红
102,201,西川
102,202,魏湾
102,203,祁岔
102,204,崔岔
102,206,水鱼
102,207,邢岔
102,208,朱山
102,209,上河
102,210,二夫
102,212,关湾
102,213,大河
102,214,王庄
102,215,高堡
102,216,七里
102,217,李堡
102,218,赵岔
102,220,四福
102,221,联盟
102,222,井沟
102,223,中寨
102,224,谷湾
103,200,郭罗
103,201,闫庙
103,202,高城寨
103,203,红林
103,204,靳坪
103,205,大路
103,206,关道岔
103,207,小山
103,208,照世坡
103,209,剡白
104,200,王沟
104,201,孔沟
104,202,蒲岔
104,203,郑湾
104,204,阴坡咀
104,205,郭湾
104,206,上杜
104,208,徐岔
104,209,郭柴
104,210,白草屲
104,211,杜河
104,212,细湾
104,213,薛胡
104,214,刘晋
104,216,店子
104,217,常坪
104,218,五方河
105,200,齐岔
105,201,杨沟
105,202,邹河
105,203,上程
105,204,程梁
105,205,上李
105,206,田岔
105,207,西岔
105,208,二堡
105,209,余湾
105,210,丁寺
105,211,老庄
105,212,同心
105,213,连湾
105,214,阴坡
105,215,柳沟
105,216,岳咀
105,217,西湾
105,218,高刘
105,219,朱川
105,220,陈河
105,221,庙堡
105,222,胡坡
105,223,贾庄
106,200,堡湾
106,201,故坪
106,202,阳屲
106,203,南门
106,204,高峡
106,205,高沟
106,206,李湾
106,207,解放
106,208,刘川
106,209,杨湾
106,210,新兴
106,211,海湾
106,212,西山沟
106,213,西张
106,214,东张
106,215,东湾
106,216,阳坡
106,217,硖口
106,218,扯弓塬
107,200,甘沟
107,201,屯堡
107,202,响河
107,203,雷黄
107,204,圪哒
107,205,闫岔
107,206,上岔
107,207,小岔
107,208,水坪
107,209,庙岔
107,210,张湾
107,211,梁岔
107,212,马坡
107,213,祁川
107,214,王川
107,215,张著
107,216,杨咀
107,217,大柳
107,218,牡丹
108,200,杨庄
108,201,陈马
108,202,冯局
108,203,甘河
108,204,红旗
108,205,靳寺
108,206,吴庙
108,207,高湾
108,208,大寨
108,209,咀头
109,200,唐山
109,201,永丰
109,202,张屲
109,203,店子
109,204,中庄
109,205,程垣
109,206,曹崖
109,207,田沟
109,208,罗林
109,209,张珍湾
109,210,页湾
109,211,曹大
109,212,柳岔
110,200,安乐
110,201,陈局
110,202,雷大
110,203,黎沟
110,204,张局
110,205,新义
110,206,兴坪
110,207,合岘
110,208,谢吕
110,209,屈岔
110,210,柴岔
110,211,秀锦
110,212,下马
110,213,后梁
110,214,曹沟
110,215,曹河
110,216,范堡
110,217,麻峡
111,200,王河
111,201,张尤
111,202,豆河
111,203,周岔
111,204,四河
111,205,岘口
111,206,黄川
111,207,麻岔
111,208,上赵
111,209,涧沟
111,210,大湾
111,211,上卢
111,212,罗岔
111,213,花沟岔
111,214,芦湾
111,215,雷河
111,216,晨光
111,217,大庄坪
111,218,田堡
111,219,王岔
111,220,石河
111,221,田河
112,200,谭店
112,201,韩川
112,202,米岔
112,203,瓦岔
112,204,靳堡
112,205,细巷
112,206,曹川
112,207,厚川
112,208,郭尹
112,209,慕岔
112,210,后岔
112,211,刘堡
112,212,中华
112,213,朱张
112,214,文坪
113,200,中湾
113,201,团庄
113,202,王岔
113,203,长岔
113,204,姚湾
113,205,页沟
113,206,双岘
113,207,李咀
113,208,胡河
113,209,樊梁
113,210,上海
113,211,尤家
114,200,后沟
114,201,刘河
114,202,大庄
114,203,雷沟
114,204,朱堡
114,205,安宁
114,206,伍坪
114,207,柳沟
114,208,陈峡
114,209,马合
114,210,杨店
114,211,阴坡
115,200,红寺
115,201,二河
115,202,丈子
115,203,庙河
115,204,玉皇
115,205,红堡
115,206,胡沟
115,207,化沟
115,208,魏沟
115,209,甘湾
115,210,王湾
115,211,张峡
115,212,白局
115,213,吊岔
115,214,文寺
115,215,寺岔
116,200,百富
116,201,苏赵
116,202,吉林
116,203,庙川
116,204,哈拉
116,205,张营
116,206,民寨
116,207,关音
116,208,坷老
116,209,程义
116,210,荞岔
116,211,原头
116,212,姚河
116,213,齐埂
201,200,张彭
201,201,潘王
201,202,吕曲
201,203,唐岔
201,205,上马
201,206,席湾
201,207,酸刺
201,208,庙咀
201,209,南坡
201,210,司桥
201,211,牟沟
206,200,羊路
206,201,胡同
206,202,阴屲
206,203,花咀
206,204,苗岘
206,205,张沟
206,206,王坪
206,208,韩马
206,209,韩店
208,200,王沟
208,202,剪岔
208,203,贾河
208,205,高窑
208,206,山庄
208,207,宋堡
208,208,侯山
208,209,中堡
208,210,山上湾
209,200,孙山
209,201,王堡
209,202,联民
209,203,大岔
209,204,麦顶
209,205,深沟
209,206,小户
209,207,樊沟
211,200,甘坡
211,201,孙湾
211,202,段岔
211,203,新店
211,204,杏湾
211,205,小湾
211,206,任刘
211,207,秦王
216,200,陈安
216,201,北集
216,202,段渠
216,203,王湾
216,204,前咀
216,205,古岔
216,207,光华
216,208,硷滩
216,209,黄湾
216,210,张安
216,211,新堡
216,212,任岔
218,200,高义
218,202,车李
218,203,尹岔
218,204,张堡
218,206,水流
218,207,东庄
218,208,杨岔
218,210,杨渠
218,212,前湾
218,215,长塬
218,218,俊峰
'''


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        county = db.scalar(select(County).where(County.code == COUNTY_CODE))
        legacy = db.scalar(select(County).where(County.code == "JINGNING"))
        if county is None:
            county = County(code=COUNTY_CODE, name="\u9759\u5b81\u53bf", status="verified")
            db.add(county)
            db.flush()
        else:
            county.name, county.status = "\u9759\u5b81\u53bf", "verified"
        if legacy is not None and legacy.id != county.id:
            for old_town in db.scalars(select(Township).where(Township.county_id == legacy.id)):
                old_town.county_id = county.id
            db.delete(legacy)

        town_source = db.scalar(select(AdministrativeSource).where(AdministrativeSource.source_url == TOWNSHIP_URL))
        if town_source is None:
            town_source = AdministrativeSource(source_name=TOWNSHIP_SOURCE, source_url=TOWNSHIP_URL,
                publication_date=date(2026, 5, 8), collection_date=date.today(),
                verification_status="verified", notes="County government page lists 17 towns and 7 townships as of 2024.")
            db.add(town_source)
            db.flush()
        else:
            town_source.source_name = TOWNSHIP_SOURCE
            town_source.verification_status = "verified"
            town_source.notes = "County government page lists 17 towns and 7 townships as of 2024."
        county.source_id = town_source.id

        # Official current page gives all names but not codes. Keep code NULL.
        township_names = ["\u57ce\u5173\u9547", "\u516b\u91cc\u9547", "\u53e4\u57ce\u9547", "\u5a01\u620e\u9547", "\u4ec1\u5927\u9547", "\u674e\u5e97\u9547", "\u7518\u6c9f\u9547", "\u754c\u77f3\u94fa\u9547", "\u66f9\u52a1\u9547", "\u96f7\u5927\u9547", "\u7ec6\u5df7\u9547", "\u57ce\u5ddd\u9547", "\u56db\u6cb3\u9547", "\u6cbb\u5e73\u9547", "\u7ea2\u5bfa\u9547", "\u53cc\u5c98\u9547", "\u539f\u5b89\u9547", "\u53f8\u6865\u4e61", "\u4f59\u6e7e\u4e61", "\u8d3e\u6cb3\u4e61", "\u6df1\u6c9f\u4e61", "\u65b0\u5e97\u4e61", "\u4e09\u5408\u4e61", "\u7075\u829d\u4e61"]
        towns = {}
        for name in township_names:
            town = db.scalar(select(Township).where(Township.county_id == county.id, Township.name == name))
            if town is None:
                town = Township(county_id=county.id, code=None, name=name,
                    type="township" if name.endswith("乡") else "town", status="verified", source_id=town_source.id)
                db.add(town)
                db.flush()
            else:
                town.name = name
                town.status, town.source_id = "verified", town_source.id
                town.type = "township" if name.endswith("\u4e61") else "town"
                town.code = None
            towns[name] = town

        village_source = db.scalar(select(AdministrativeSource).where(AdministrativeSource.source_url == VILLAGE_URL))
        if village_source is None:
            village_source = AdministrativeSource(source_name=VILLAGE_SOURCE, source_url=VILLAGE_URL,
                publication_date=date(2019, 1, 1), collection_date=date.today(),
                verification_status="pending", notes="Historical 2019 statistical codes; requires reconciliation against current county list before public use.")
            db.add(village_source)
            db.flush()
        else:
            village_source.source_name = VILLAGE_SOURCE
            village_source.verification_status = "pending"
            village_source.notes = "Historical 2019 statistical codes; requires reconciliation against current county list before public use."

        villages = 0
        town_suffix = {"100":"\u57ce\u5173\u9547", "101":"\u5a01\u620e\u9547", "102":"\u754c\u77f3\u94fa\u9547", "103":"\u516b\u91cc\u9547", "104":"\u674e\u5e97\u9547", "105":"\u53e4\u57ce\u9547", "106":"\u4ec1\u5927\u9547", "107":"\u7518\u6c9f\u9547", "108":"\u57ce\u5ddd\u9547", "109":"\u66f9\u52a1\u9547", "110":"\u96f7\u5927\u9547", "111":"\u56db\u6cb3\u9547", "112":"\u7ec6\u5df7\u9547", "113":"\u53cc\u5c98\u9547", "114":"\u6cbb\u5e73\u9547", "115":"\u7ea2\u5bfa\u9547", "116":"\u539f\u5b89\u9547", "201":"\u53f8\u6865\u4e61", "206":"\u4f59\u6e7e\u4e61", "208":"\u8d3e\u6cb3\u4e61", "209":"\u6df1\u6c9f\u4e61", "211":"\u65b0\u5e97\u4e61", "216":"\u4e09\u5408\u4e61", "218":"\u7075\u829d\u4e61"}
        for line in RAW.strip().splitlines():
            suffix, local_code, short_name = (part.strip() for part in line.split(","))
            town = towns[town_suffix[suffix]]
            code = COUNTY_CODE + suffix + local_code
            name = short_name + "\u6751"
            existing = db.scalar(select(Village).where(Village.code == code))
            if existing:
                continue
            duplicate = db.scalar(select(Village).where(Village.township_id == town.id, Village.name == name))
            if duplicate:
                continue
            db.add(Village(township_id=town.id, code=code, name=name, status="pending", source_id=village_source.id))
            villages += 1
        db.commit()
        print(f"Seeded county {COUNTY_CODE}; {len(township_names)} verified townships; {villages} pending historical village records.")
        print("No village boundaries, transactions, real quotes, or credentials were created.")


if __name__ == "__main__":
    main()
