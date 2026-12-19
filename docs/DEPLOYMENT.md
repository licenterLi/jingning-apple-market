# 0 元方案部署说明

## 1. 目标架构

| 层 | 免费服务 | 地址形式 | 说明 |
|---|---|---|---|
| 前端 | GitHub Pages | `https://<GitHub用户名>.github.io/jingning-apple-market/` | React + TypeScript + Vite 静态产物，由 GitHub Actions 构建 |
| 后端 | Render Free Web Service | `https://<Render服务名>.onrender.com` | FastAPI + Uvicorn，启动时先执行 Alembic 迁移 |
| 数据库 | Neon Free Postgres | 仅保存于 Render 环境变量 `DATABASE_URL` | 使用 PostGIS；不使用 SQLite，避免免费实例重启后磁盘数据丢失 |

不购买自定义域名，不使用云服务器，不涉及备案。

## 2. 本地准备与已验证项

### 本地构建验证

已在本机执行：

- `npm ci --prefix frontend --no-audit`：依赖安装成功；首次失败是本机代理指向 `127.0.0.1:7890` 但代理未运行，绕过代理后成功。
- `npm run build --prefix frontend`：TypeScript 编译和 Vite 打包成功。
- 模拟 GitHub Actions 环境：`GITHUB_ACTIONS=true`、`GITHUB_REPOSITORY=<owner>/jingning-apple-market`，产物中静态资源路径为 `/jingning-apple-market/assets/...`，路由 basename 为 `/jingning-apple-market/`。
- 后端 Python 模块在本地 `.venv` 中可导入；生产配置仍需在 Render 上用真实环境变量验证。

### 必须排除在 Git 之外的文件

`.gitignore` 已覆盖：

- `.env`、`.env.*`（保留 `.env.example`）
- `backend/.venv/`、`backend/__pycache__/`、`*.pyc`、`.pytest_cache/`
- `*.db`、`*.sqlite3`、`backend/jingning_dev.db`、`backend/migration_autogen.db`
- `node_modules/`、`frontend/dist/`
- `logs/`、`*.log`、`.DS_Store`

提交前必须用以下命令确认：

```powershell
git status --short
git check-ignore backend/.env backend/jingning_dev.db backend/.venv frontend/node_modules logs/backend-lan.log
```

## 3. 仓库与 GitHub Pages 配置

### 3.1 分支与远端

已完成（2026-12-19）：本地分支 `main`，首个提交 `82eb4f2`；远端地址 `https://github.com/licenterLi/jingning-apple-market.git` 已关联并推送。

如在新机器复刻，指引为：

1. 确认分支为 `main`，仓库名必须为 `jingning-apple-market`。

```powershell
git remote add origin https://github.com/licenterLi/jingning-apple-market.git
git push -u origin main
```

### 3.2 GitHub Pages

已完成：Settings → Pages → Source 选择 **GitHub Actions**；`Deploy frontend to GitHub Pages` 工作流构建并发布成功，页面 https://licenterli.github.io/jingning-apple-market/ 返回 200，静态资源路径 `/jingning-apple-market/assets/...` 与 404 回退均验证可访问。

复刻时的网页操作路径：

1. 打开仓库 `https://github.com/<GitHub用户名>/jingning-apple-market`。
2. **Settings → Pages**。
3. **Source** 选择 **GitHub Actions**，不要选择 `Deploy from a branch`。
4. 推送后进入 **Actions** 标签页，查看 `Deploy frontend to GitHub Pages` 的 `build` 和 `deploy` 任务。

### 3.3 Actions Variables

在后端地址确定后，配置非敏感构建变量：

**Settings → Secrets and variables → Actions → Variables → New repository variable**

- Variable name：`VITE_API_URL`
- Value：`https://<Render服务名>.onrender.com/api/v1`

要求：HTTPS 开头，以 `/api/v1` 结尾，不额外加尾斜杠。

已完成（2026-12-19）：`VITE_API_URL=https://jingning-apple-market.onrender.com/api/v1` 已配置并通过重新构建验证（产物 bundle 中已内联该地址）。

前端默认值是 `/api/v1`；若 Pages 上未配置后端绝对地址，页面仍可打开，但公网浏览器不会走本地代理，行情请求会失败。

### 3.4 子路径与刷新

`frontend/vite.config.ts` 会从 `GITHUB_REPOSITORY` 读取仓库名生成 base：

- GitHub Actions：`/<仓库名>/`
- 本地开发：`/`

工作流会把 `frontend/dist/index.html` 复制为 `404.html`，用于 GitHub Pages 子路由兜底。注意：GitHub Pages 的 `404.html` 是静态回退；深链接刷新可回退到应用入口，若浏览器缓存旧资源，强制刷新即可。

## 4. 后端 Render 配置

已完成（2026-12-19）：Web Service `jingning-apple-market` 已创建并部署成功，公网地址为 `https://jingning-apple-market.onrender.com`；`/api/v1/health`、`/options`、`/areas/townships` 等接口全部 200。生产环境变量（`DATABASE_URL`、`JWT_SECRET`、`FRONTEND_ORIGINS`、`APP_ENV`、`ACCESS_TOKEN_MINUTES`、`QUOTE_EXPIRY_DAYS`）已按下方清单配置。

### 4.1 已添加的部署文件

- `backend/Dockerfile`：Python 3.12-slim，安装依赖、复制后端/脚本/数据目录，启动命令执行 `alembic upgrade head` 后启动 Uvicorn。
- `render.yaml`：Free 计划 Web Service，健康检查路径 `/api/v1/health`。
- `backend/requirements.txt`：已有 `psycopg[binary]`，并补充 `psycopg2-binary` 以兼容常见 Postgres 驱动组合。

### 4.2 Render 网页操作路径

1. 登录 Render 控制台。
2. **New → Web Service**。
3. 选择已推送的 GitHub 仓库；若首次使用，需授权 Render 访问 GitHub。
4. 选择 **Docker**，确认 Dockerfile 为 `./backend/Dockerfile`；或使用仓库根目录 `render.yaml` 自动配置。
5. Plan 选择 **Free**。
6. 配置环境变量后点击 **Deploy**。

### 4.3 Render 环境变量清单

| 变量名 | 值 | 说明 |
|---|---|---|
| `APP_ENV` | `production` | 生产模式；启动时校验数据库、JWT 密钥和 CORS |
| `DATABASE_URL` | Neon 连接串 | 形如 `postgresql+psycopg://<user>:<password>@<host>/<db>?sslmode=require`；也可使用 `postgresql://` |
| `JWT_SECRET` | 强随机字符串 | 至少 32 字符；不要写进仓库、前端或日志 |
| `FRONTEND_ORIGINS` | `https://<GitHub用户名>.github.io` | 逗号分隔多个来源；禁止 `*` 和 localhost |
| `ACCESS_TOKEN_MINUTES` | `60` | 可选，访问令牌有效期 |
| `QUOTE_EXPIRY_DAYS` | `30` | 可选，报价过期天数 |

生产环境会关闭 `/docs` 和 `/openapi.json`；本地开发环境保留。

### 4.4 随机密钥生成（PowerShell）

不要把生成的密钥写入仓库或聊天记录之外的持久文件。

```powershell
$bytes = New-Object byte[] 48
[System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToBase64String($bytes)
```

将输出值填入 Render 的 `JWT_SECRET`。

## 5. Neon 数据库初始化

已完成（2026-12-19）：项目 `jingning-apple-market`（ID `aged-brook-57478898`，组织 `org-odd-meadow-32364361`）已通过 `neon init` 链接，连接串存放于本地 `.env.local`（已被 `.gitignore` 忽略）。初始化结果如下：

| 项目 | 结果 |
|---|---|
| Alembic 迁移 | `0001_initial` → `0007_discussions` 全部应用 |
| PostGIS | 扩展已启用，版本 3.6.4（迁移自带 `CREATE EXTENSION IF NOT EXISTS postgis`，无需手动执行） |
| 县级与乡镇 | 1 县（620826 静宁县）+ 24 乡镇（verified） |
| 村名 | 333 条（2019 年统计编码整理，pending，未公开） |
| 品种/等级 | 4 品种（红富士/秦冠/嘎啦/其他）+ 5 等级（特级/一级/二级/三级/统货） |
| 苹果园面积 | 24 乡镇全部回填，合计 589103.98 亩（来源《静宁统计年鉴—2019》） |
| 交易方式 | 预置 5 项：整车收购、地头直采、产地批发、电商直发、零星零售 |
| 管理员 | `admin` 已创建（Argon2 哈希，随机强密码，通过会话单独交付；可随时用 `create_admin.py` 重置） |

复刻步骤：

1. `neon init --agent claude-code --org-id <org-id> --project-id <project-id>` 链接项目。
2. 执行迁移与种子：

```powershell
cd backend
python -m alembic upgrade head
python ..\scripts\seed_config.py
python ..\scripts\seed_official_admin.py
python ..\scripts\import_planting_area.py
```

3. 创建管理员账号（密码不要写入 Git、日志或前端代码）：

```powershell
cd backend
python ..\scripts\create_admin.py admin "<16位以上随机强密码>"
```

### 5.5 交易方式

`seed_config.py` 只初始化品种和等级；本项目在线上初始化时以参考数据方式补录了 5 项交易方式（见上表），避免交易方式为空导致提交报价 422。管理员登录后台后可在交易方式管理页增改。

## 6. 验收清单（线上）

以下项目必须在真实公网地址完成后逐项记录实际返回；未执行前标记为“未验证”。

| 验收项 | 命令/操作 | 预期 |
|---|---|---|
| 后端健康检查 | `Invoke-WebRequest -Uri "https://<Render域名>/api/v1/health" -NoProxy` | 200，返回 `status: ok` |
| 前端首页 | 打开 `https://<用户名>.github.io/jingning-apple-market/` | 页面骨架正常，静态资源无 404 |
| 行情总览 | 首页加载总览、乡镇列表、趋势 | 接口返回真实数据或明确空状态 |
| 行情地图 | 打开 `/map` | 地图和乡镇面积/价格标注正常加载 |
| 价格查询 | 打开 `/prices` 筛选 | 报价列表正常返回 |
| 讨论区 | 打开 `/discussions` | 列表正常；发帖/回复需登录 |
| 提交报价 | 登录后打开 `/submit` | 表单可选交易方式、品种、等级并提交；待审核状态 |
| 管理员登录 | `/login` 输入管理员账号 | 登录后进入 `/admin`，角色为 admin |
| 深链接刷新 | 直接访问 `/map` 或 `/discussions` | 回退到应用入口，不白屏 |

本机访问 `127.0.0.1` 时，PowerShell 请求必须带 `-NoProxy`，避免走本机失效代理。

## 7. 备份与恢复

免费 Neon 数据库仍需手动备份。建议定期在本机或另一台机器执行：

```powershell
pg_dump --format=custom --file="neon-backup-YYYYMMDD.dump" "$DATABASE_URL"
```

备份文件加密后保存到独立位置，不要提交到 Git。恢复到空目标库：

```powershell
pg_restore --clean --if-exists --dbname="$RESTORE_DATABASE_URL" neon-backup-YYYYMMDD.dump
```

定期在隔离数据库演练恢复；不要在生产库执行清空或覆盖迁移。

## 8. 免费实例限制

- **Render Free**：约 15 分钟无请求后休眠；冷启动首次请求可能等待 30–60 秒甚至更久，连续第二次请求通常恢复。
- **Render Free**：单实例、无持久本地磁盘，因此不能把 SQLite 当作生产库。
- **Neon Free**：项目可能自动挂起；连接和计算容量受免费额度限制。
- **GitHub Pages**：静态站点托管，不运行后端逻辑；国内访问速度和可达性可能不稳定。
- 免费方案不包含 SLA、自动扩容、独立备份空间或商业技术支持。

## 9. 验收结果（2026-12-19）

全部基础部署项已完成：GitHub 仓库与推送、Pages 构建与发布（HTTP 200）、Neon 迁移与种子数据、PostGIS 扩展、交易方式与管理员账号、Render 服务与健康检查（`https://jingning-apple-market.onrender.com/api/v1/health` → 200）、`APP_ENV=production` 启动校验与 CORS 正常、`VITE_API_URL` 回填并重跑 Actions（bundle 内已内联新地址）。

线上五条链路 + 后台网页走查（浏览器实际操作）：

| 验收项 | 结果 |
|---|---|
| 行情总览 `/` | 24 乡镇列表、品种/等级筛选、KPI 与趋势空状态（样本不足）均正确；统计接口返回 0 条报价 |
| 行情地图 `/map` | 页面正常，"地图边界待补充"空状态；后续可在后台"行政区划→导入地图边界"补充 GeoJSON |
| 价格查询 `/prices` | 正常渲染，报价列表为空态 |
| 行情分析 `/trends` | 正常渲染 |
| 讨论区 `/discussions` | 未登录显示"登录后参与"；登录后发帖成功、作者名脱敏（adm***）；后台隐藏成功且写入审计日志 |
| 提交报价 `/submit` | 未登录提示先登录；登录后表单可选交易方式（5 项）/品种（4）/等级（5）/已核验乡镇（24）；提交成功显示"当前状态：pending"；后台审核拒绝成功 |
| 管理员 `/login` → `/admin` | admin 登录成功进入审核后台；报价审核、讨论管理（隐藏/恢复）、行政区划（导入审核）、数据统计各页均正常 |
| 深链接刷新 | `/map`、`/prices`、`/discussions` 等直接访问经 404.html 回退正常进入应用（URL 状态码为 404 属 GitHub Pages 静态回退的设计行为） |
| 控制台 | 无 JS 运行错误；仅无害的 favicon 404 与深链接 404 回退记录 |
| 数据洁净度 | 线上库保持 0 条已审核报价；本次走查的测试报价已拒绝、测试讨论已隐藏 |

已清理：测试报价（拒绝入审计）、测试讨论帖（隐藏）。

注意项：

- **Render 冷启动**：免费实例约 15 分钟无请求后休眠，冷启动首请求可能 30–60 秒；前端 axios 超时为 8 秒，冷启动后的首次打开可能出现部分面板（如报价列表）为空，刷新即可恢复（实例随后保持活跃约 15 分钟）。
- **演示文案残留**：前端 `<div className="demo-data-notice">` 横幅"当前报价和行情统计包含 1000 条合成样例"及总部页脚"当前行情含模拟演示报价"为本地演示期遗留文案，线上库并未导入任何演示报价，文案与线上实际不符（本验收未改动前端源码，是否移除需确认后另发一版构建）。
- 截图存于 `.playwright-mcp/acceptance/`（已被 .gitignore 忽略）。
