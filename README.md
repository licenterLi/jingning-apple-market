# 静宁苹果行情地图

面向静宁县苹果产地行情的响应式 Web 平台，遵循“真实数据、可追溯审核、样本不足不生成参考价”。已录入政府当前页面确认的24个乡镇；333个村名来自2019年统计用区划代码整理，仅作为待复核记录，不会公开展示。系统没有虚构报价或地图边界。

页面：行情总览（按品种/等级口径筛选）、行情地图（整屏地图标注乡镇平均价与苹果园面积）、价格查询、行情分析、讨论区（需登录发帖/回复，发布前做辱骂用语拦截）、我的报价、管理后台（仅 admin 角色可见，含报价审核、讨论管理、行政区划、数据统计）。

## 目录

- `frontend/` React + TypeScript + Vite 移动优先前端
- `backend/` FastAPI、SQLAlchemy、Alembic API
- `data/admin/` 行政区划 XLSX/CSV 模板
- `docs/` 架构、数据规范、数据库、API、部署、隐私和验收说明
- `IMPLEMENTATION_PLAN.md` Phase 0–9 实施路线

## 本地启动

后端：

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

前端另开终端：

```powershell
cd frontend
npm install
npm run dev
```

本地 SQLite 初始化乡镇和有来源的待核验历史村名：

```powershell
cd backend
python ..\scripts\seed_official_admin.py
```

该脚本可重复运行，不创建报价或地图几何。生产数据库必须先执行 Alembic 迁移，再运行同一脚本。

本地想查看审核后台（`/admin`），需要先建一个管理员账号：

```powershell
cd backend
python ..\scripts\create_admin.py admin JGadmin2026
```

同一用户名重复执行会重置密码并恢复启用状态。仅用于本地开发，生产环境请使用独立强密码并妥善保管。

如需界面演示数据，可运行 `python ..\scripts\seed_demo_quotes.py`，它会写入 1000 条带“演示数据·非真实报价”标记的合成报价，可重复执行且不会污染真实报价。

乡镇苹果园面积（亩）来自 `data/township_planting_area.csv`，数值取自《静宁统计年鉴—2019》“果园变动及生产情况（苹果园面积）”，统计年度为 2018 年末：

```powershell
cd backend
python ..\scripts\import_planting_area.py
```

脚本按乡镇名称匹配更新，可重复执行；更换数据时只需改 CSV 再跑一次。

开发时 SQLite 可直接运行。Vite 会把 `/api` 代理到 `http://localhost:8000`；端口不同可设置 `VITE_DEV_API_TARGET`。后端文档位于 `http://localhost:8000/docs`。

Windows 如需生成 Excel 主模板：`python scripts/create_admin_template.py`。其五张工作表和 CSV 列含义见 [ADMIN_DATA.md](docs/ADMIN_DATA.md)。

## 关键业务规则

- 24个乡镇已按静宁县民政局截至2024年行政区划页面核验并可用于乡镇级功能；333条历史村名保持 pending，人工与现行名册核对前不公开。
- 用户报价默认为 pending；只有 approved/flagged 报价参与统计，flagged 状态保留异常标识。
- 区域/交易方式/品种/等级/时间窗口分组计算。统计按当前层级从原始报价重新计算，不平均下级均价。
- 用户去重后少于 3 条不生成参考价；否则排序删除一条最高和一条最低，再用整数分四舍五入计算平均值。
- 交易方式已按苹果产地交易场景预置 5 项：整车收购、地头直采、产地批发、电商直发、零星零售；管理员可在后台交易方式管理页增改。
- 用户使用账号密码注册和登录；无需手机号或短信服务。密码使用 Argon2 哈希存储。
- 讨论区发帖/回复需登录；发布前做用语检查，命中辱骂词直接拒绝（422），管理端可隐藏/恢复并记录原因。

详细范围见 [需求边界](docs/REQUIREMENTS.md)、[数据字典](docs/DATA_DICTIONARY.md) 和 [实现计划](IMPLEMENTATION_PLAN.md)。

## 部署

0 元公网方案：前端 GitHub Pages，后端 Render Free Web Service，数据库 Neon Free Postgres（PostGIS）。

- 前端地址：https://licenterli.github.io/jingning-apple-market/ （已上线）
- 后端 API：https://jingning-apple-market.onrender.com/api/v1 （已上线）
- 仓库：https://github.com/licenterLi/jingning-apple-market ，Pages Source 选择 **GitHub Actions**。
- GitHub Actions Variables 配置 `VITE_API_URL=https://jingning-apple-market.onrender.com/api/v1`。
- Render 环境变量：`APP_ENV=production`、`DATABASE_URL`、`JWT_SECRET`、`FRONTEND_ORIGINS`。

API 必须单独部署并使用 PostgreSQL + PostGIS。部署、备份、初始化脚本、免费实例限制和验收清单见 [DEPLOYMENT.md](docs/DEPLOYMENT.md)。生产环境须使用 HTTPS、强随机 JWT 密钥、严格 CORS 和服务器端环境变量。无需短信配置。不要把 `.env`、用户个人信息、数据库文件、虚拟环境或密钥提交到 Git。

## 项目进度

按 Phase 0–9 搭建了运行骨架、数据模型、API、统计引擎、响应式页面、行政区数据、导入模板和部署文档。乡镇与待核验村名来源见 [行政区数据说明](docs/ADMIN_DATA.md)。

上线进度（2026-12-19）：

- 前端已上线 GitHub Pages：https://licenterli.github.io/jingning-apple-market/ ，静态资源、404 子路由回退与 `VITE_API_URL` 注入已验证（bundle 内置 Render API 地址）。
- 后端已上线 Render Free：https://jingning-apple-market.onrender.com ，`/api/v1/health` 返回 200，启动即自动执行 Alembic 迁移。
- 数据库已初始化：Neon Free Postgres（项目 `aged-brook-57478898`），Alembic 迁移 `0001`–`0007` 已应用，PostGIS 3.6.4 可用；1 县、24 乡镇（verified）、333 条待复核村名、4 品种、5 等级、5 交易方式、24 乡镇果园面积（合计 589103.98 亩）与管理员账号均已就位。
- 线上验收已通过（2026-12-19）：首页总览（24 乡镇、空状态正确）、行情地图（边界待补充空状态）、价格查询、行情分析、讨论区（登录发帖/回复→后台隐藏）、提交报价（表单提交→后台待审→拒绝入审计）、管理员后台各页、深链接刷新；控制台无 JS 错误。生产库保持 0 条已审核报价，测试数据均已清理。
