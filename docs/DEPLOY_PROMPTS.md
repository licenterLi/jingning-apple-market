# 0 元档上线提示词包（GitHub Pages + Render + Neon）

用法：把「主提示词」整段发给 AI（或按 01→07 逐条发）。每条都带验收标准，做完一条再发下一条，出错更容易定位。
所有值以 `<>` 标注的是需要你替换的真实信息，不要把它们原样发出去。

---

## 00 主提示词（一次跑完全程）

```
你是我的部署工程师。目标：把我的「静宁苹果行情平台」用 0 元方案发布到公网，前端 GitHub Pages，后端 Render 免费实例，数据库 Neon 免费 Postgres。全程不要产生任何费用，不要购买域名或服务器。

项目情况：
- 本地路径 F:\KAifa\APPleGIS，Windows 11 + PowerShell 7，仓库当前在 master 分支且没有任何提交。
- 前端 frontend/：React + TypeScript + Vite，路由用 react-router-dom 的 BrowserRouter；src/api.ts 里 baseURL = import.meta.env.VITE_API_URL || '/api/v1'。
- 前端 vite.config.ts 中 base 在 GITHUB_ACTIONS 环境下固定为 '/jingning-apple-market/'。
- 已有工作流 .github/workflows/deploy-frontend.yml：只在 main 分支 push 且改动 frontend/** 时触发，构建时读取仓库变量 VITE_API_URL，并把 dist/index.html 复制成 404.html。
- 后端 backend/：FastAPI + SQLAlchemy + Alembic，入口 app.main:app，SQLite 开发库 backend/jingning_dev.db，APP_ENV=production 时会校验 DATABASE_URL 必须是 PostgreSQL 以及 JWT_SECRET 已设置。
- 脚本：scripts/create_admin.py、scripts/seed_config.py、scripts/seed_official_admin.py、scripts/import_planting_area.py、scripts/seed_demo_quotes.py。
- 敏感文件：backend/.env、backend/*.db、backend/.venv、frontend/node_modules、logs/ 一律不得提交。

你要按顺序完成：
1. 整理仓库：核对 .gitignore，初始化首个提交，把分支改名 main，不要提交任何密钥、数据库文件或虚拟环境。
2. 前端上线：确保 GitHub Pages 能正常构建；仓库名必须是 jingning-apple-market（或同步修改 base 为实际仓库名）；在仓库 Actions Variables 指导我填 VITE_API_URL；确保刷新子路由不 404。
3. 后端上线：给后端加 Dockerfile 和 render.yaml（Free 计划），启动命令先跑 alembic upgrade head 再起 uvicorn，端口用平台注入的 PORT。
4. 数据库：在 Neon 建免费 Postgres，连接串带 sslmode=require；迁移、导入配置与 24 个乡镇数据、重建管理员账号（密码用强随机，不要沿用本地演示密码）。
5. 收紧配置：APP_ENV=production、长随机 JWT_SECRET、FRONTEND_ORIGINS 只允许 Pages 域名、CORS 精确到该域名。
6. 验收：逐项验证健康检查、公开行情、登录、提交报价、行情地图、讨论区列表；任何一项失败必须给出实际命令和实际返回，不许猜。

约束：
- 每一步先说明要执行什么、影响哪些文件，再执行；命令用 PowerShell 语法（不要 bash 语法）。
- 不要编造成功结果；看不到输出就说不确定，并给出重新验证的命令。
- 不要提交或打印完整密钥；密钥只放平台环境变量。
- 遇到需要我在网页上点击的步骤（建仓库、开 Pages、建 Render 服务、建 Neon 项目），停下来给我逐步点击路径，等我确认后再继续。

最终交付：
- 公网前端地址 + 后端健康检查地址
- 一份「线上环境变量清单」（键名列出，值用 **** 代替）
- 一份「验收结果表」：项目 / 实际结果 / 证据（命令或返回片段）
- 已知限制：Render 休眠冷启动、Neon 自动挂起、GitHub Pages 国内访问不稳定
```

---

## 01 仓库整理与首次提交

```
在 F:\KAifa\APPleGIS 完成仓库初始化，准备推送到 GitHub。

要求：
1. 检查 .gitignore 是否覆盖：backend/.env、backend/*.db、backend/.venv/、frontend/node_modules/、frontend/dist/、logs/、__pycache__/、*.pyc、.pytest_cache/、.DS_Store。
2. 把我这份「提示词包」docs/DEPLOY_PROMPTS.md 一并纳入版本管理（它是部署说明，不含密钥）。
3. 初始化首个提交，提交信息写清楚这是「行情平台首版：总览/地图/价格/趋势/讨论区/管理后台」。
4. 把当前分支从 master 改名为 main。
5. 输出：git status 的干净状态、分支名、提交哈希、以及被忽略的关键文件确认（用 git check-ignore 验证 .env 和 .db 确实被忽略）。
6. 不要执行 git push，等我建好远端仓库给我 remote add 和 push 的命令。

验收：git log 有且仅有 1 个提交；git check-ignore backend/.env backend/jingning_dev.db 都有输出；工作区无未跟踪的敏感文件。
```

---

## 02 前端发布到 GitHub Pages

```
现在把前端发布到 GitHub Pages（0 元）。

我的仓库地址是 <https://github.com/用户名/jingning-apple-market>，分支 main。

要求：
1. 先确认 base 路径：如果仓库名就是 jingning-apple-market，保持现状；如果不是，告诉我需要改哪一行，并改成按 process.env.GITHUB_ACTIONS ? '/实际仓库名/' : '/'。
2. 检查 BrowserRouter 在 Pages 上的刷新问题：工作流已把 index.html 复制为 404.html，请确认这样能兜住 /map、/discussions/:id 这类深链接；如果不能，给出最小修改方案（不要引入 hash 路由）。
3. 给我一份逐步点击路径：仓库 Settings → Pages → Source 选 GitHub Actions；Settings → Secrets and variables → Actions → Variables 新建 VITE_API_URL。
4. 告诉我 VITE_API_URL 应该填什么形态（必须是 https 开头、以 /api/v1 结尾，指向后端域名，不能带结尾斜杠以外的多余路径）。
5. push 之后，教我如何看 Actions 运行结果和失败日志；构建失败时逐条判断是 Node 版本、依赖锁文件、TypeScript 报错还是 base 路径问题。

验收：Actions 里 Deploy 任务成功；打开 https://<用户名>.github.io/jingning-apple-market/ 能看到首页骨架；直接访问 /map 刷新不 404。此时接口报错是预期的，下一步解决。
```

---

## 03 后端部署到 Render（免费实例）

```
给 backend/ 加容器化部署配置，部署到 Render Free 计划。

要求：
1. 新建 backend/Dockerfile：基于 python:3.12-slim，先装 requirements.txt（利用层缓存），再复制代码；安装 curl 供健康检查；启动命令用 shell 形式，先 `alembic upgrade head` 再 `uvicorn app.main:app --host 0.0.0.0 --port $PORT`。
2. 新建根目录 render.yaml：一个 web 服务，runtime docker，dockerfilePath ./backend/Dockerfile，plan free，healthCheckPath /api/v1/health，环境变量只写键名与说明，值用 sync: false（不要写死密钥）。
3. 列出我必须在 Render 控制台填的环境变量：APP_ENV=production、DATABASE_URL、JWT_SECRET、FRONTEND_ORIGINS，以及任何代码里读到的其他必填项——请先在代码里搜一遍 settings，按真实字段名给，不要凭印象。
4. 提醒我 Free 实例的行为：15 分钟无请求休眠、冷启动 30–60 秒、单实例、无持久磁盘，因此数据库绝对不能再用 SQLite。
5. 给我逐步点击路径：New → Web Service → 连接 GitHub 仓库 → 选择 render.yaml 或手动填 Dockerfile 路径 → 填环境变量 → Deploy。

验收：/api/v1/health 返回 {"status":"ok"}；Render 日志里能看到 alembic 迁移成功、uvicorn 启动在 10000 端口。
```

---

## 04 Neon 免费 Postgres + 数据初始化

```
在 Neon 建免费 Postgres 并初始化线上数据。

要求：
1. 给我 Neon 的逐步操作：新建 Project（区域选离中国最近的，如新加坡）、拿到 pooled 连接串、确认 sslmode=require。
2. 说明 SQLAlchemy 连接串的正确写法（postgresql+psycopg:// 还是 postgresql://，以我 requirements.txt 里实际驱动为准），不要给错驱动名。
3. 迁移与初始化顺序：alembic upgrade head → seed_config → seed_official_admin → import_planting_area（面积数据）→ 是否灌 1000 条演示报价，由我决定，默认不灌，因为线上要真实数据。
4. 管理员账号：用 scripts/create_admin.py 建，账号 admin，密码要求 16 位以上随机且包含大小写数字符号；告诉我怎么生成（PowerShell 一行命令），不要把明文密码写进仓库或日志。
5. 验证：查 township 数量应为 24、planting_area_mu 非空、配置表里品种/等级/交易方式齐全；交易方式为空会导致用户无法提交报价，必须点名提醒。

验收：线上库 24 个乡镇、面积字段齐全、能用一个 admin 账号登录成功。
```

---

## 05 配置收紧与 CORS

```
线上配置收紧，避免上线即被扫。

要求：
1. APP_ENV=production，确认启动时对 DATABASE_URL（Postgres）与 JWT_SECRET 的校验真的生效。
2. JWT_SECRET 用 48 字节随机（PowerShell 生成命令给我），只放 Render 环境变量。
3. FRONTEND_ORIGINS 只允许 Pages 域名（https://<用户名>.github.io），不要用 *；确认后端 CORS 中间件按这个变量生效。
4. 检查是否还有演示用账号（e2e_tester）或弱密码存在线上库，有就删除或改密。
5. 检查 /docs 与 /openapi.json 是否要对外暴露；给我建议（演示阶段可留，正式可关）。
6. 列出所有可能泄漏密钥的位置：前端打包产物里是否出现密钥、日志里是否打印连接串、render.yaml 是否写死值。

验收：用 curl 从非白名单 Origin 请求接口，CORS 头不带 Access-Control-Allow-Origin；前端域名请求正常。
```

---

## 06 端到端验收

```
线上端到端验收，逐项给命令和实际返回，不要只说「应该可以」。

清单：
1. 后端健康检查 GET /api/v1/health。
2. 公开行情 GET /api/v1/statistics/overview 与带品种/等级参数的版本。
3. 乡镇列表 GET /api/v1/areas/townships?county_id=...，确认 24 个且 planting_area_mu 有值。
4. 登录 POST /api/v1/auth/login（admin），拿到 token 后 GET /api/v1/auth/me 角色为 admin。
5. 普通用户访问 GET /api/v1/admin/quotes 必须 403。
6. 提交一条报价 → 管理员审核通过 → 公开价格查询能看到，且品种/等级/交易方式三个名称都在。
7. 讨论区：列表、发帖、回复、管理端隐藏后公开列表不再出现。
8. 前端：首页、地图、价格查询、行情分析、讨论区、我的报价、管理后台逐个截图或描述实际渲染结果；特别确认刷新深链接不 404、控制台无红色报错。
9. 冷启动体验：故意等 20 分钟不访问，记录首次请求耗时。

输出一张表：项目 / 预期 / 实际 / 证据 / 结论（通过或未通过）。未通过项给出定位方向，不许改预期来凑通过。
```

---

## 07 上线后排错对照表

```
线上出问题时按这张表定位，先给证据再给结论。

- 页面白屏、控制台 404 加载 /assets/*.js → base 路径与仓库名不一致。
- 刷新 /map 或 /discussions/xxx 返回 404 → Pages 缺少 404.html 兜底，或 SPA 回退没生效。
- 页面能开但所有数据空、控制台 CORS 报错 → FRONTEND_ORIGINS 与实际访问域名不一致，或漏了 https。
- 接口 502/超时 30 秒以上 → Render 冷启动，属于预期；连续两次请求应恢复。
- 接口 500 且日志报 relation does not exist → 迁移没跑，检查启动命令是否包含 alembic upgrade head。
- 登录 401 但密码正确 → JWT_SECRET 变更导致旧 token 失效，重新登录即可；或 Authorization 头没带。
- 提交报价 422 提示交易方式缺失 → 配置表为空，需先 seed_config 或后台新增交易方式。
- 重启后数据回退 → 仍在用 SQLite，必须切 Postgres。
- Pages 国内打不开 → 预期内，这是后面迁移国内服务器的理由，不是 bug。
```

---

## 08 两周后迁移到国内（备用）

```
验证有效、准备迁到腾讯云轻量时用这条。

要求：
1. 复用同一份 Docker 镜像，只改环境变量：DATABASE_URL、JWT_SECRET（沿用旧值，避免用户被踢下线）、FRONTEND_ORIGINS（改成新域名）。
2. 数据迁移：pg_dump 从 Neon 导出 → pg_restore 到新库；给命令时注意 custom 格式与 --no-owner。
3. 前端只需把 VITE_API_URL 改成新后端地址重新构建；base 从 '/jingning-apple-market/' 改回 '/'。
4. 列出备案期间可先做的准备：装 Docker、配 Nginx 反代、申请免费证书、把域名解析先指到服务器但不上线。
5. 切换顺序建议：先切后端并验证，再切前端，最后关掉 Render 服务，避免同时两个环境写库。

验收：新域名下四条链路全通，旧 Pages 地址仍可访问但接口指向新后端，数据库记录数与切换前一致。
```
