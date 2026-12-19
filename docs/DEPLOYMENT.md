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

当前本地仓库尚未提交。准备工作完成后：

1. 确认分支为 `main`。
2. 在 GitHub 新建公开仓库，仓库名必须为 `jingning-apple-market`。
3. 关联远端并推送：

```powershell
git remote add origin https://github.com/<GitHub用户名>/jingning-apple-market.git
git push -u origin main
```

### 3.2 GitHub Pages

GitHub 网页操作路径：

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

前端默认值是 `/api/v1`；若 Pages 上未配置后端绝对地址，页面仍可打开，但公网浏览器不会走本地代理，行情请求会失败。

### 3.4 子路径与刷新

`frontend/vite.config.ts` 会从 `GITHUB_REPOSITORY` 读取仓库名生成 base：

- GitHub Actions：`/<仓库名>/`
- 本地开发：`/`

工作流会把 `frontend/dist/index.html` 复制为 `404.html`，用于 GitHub Pages 子路由兜底。注意：GitHub Pages 的 `404.html` 是静态回退；深链接刷新可回退到应用入口，若浏览器缓存旧资源，强制刷新即可。

## 4. 后端 Render 配置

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

### 5.1 Neon 网页操作

1. 登录 Neon 控制台，新建 Project。
2. 区域选择距离中国网络较近的可选区域；创建免费 Postgres。
3. 复制 **pooled connection string**。
4. 在连接串前按 SQLAlchemy 方言调整：若驱动使用 `psycopg`，可写为 `postgresql+psycopg://...`；若使用 `psycopg2`，可写为 `postgresql+psycopg2://...`。代码同时接受 `postgresql://` 形式。
5. 确认连接参数保留 `sslmode=require`。

### 5.2 PostGIS 扩展

模型和迁移包含 PostGIS Geometry 字段。Alembic 迁移 `0001_initial.py`、`0002_schema_compat.py` 已在 PostgreSQL 上执行：

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
```

如果 Render 启动日志提示扩展不存在，再在 Neon SQL Editor 手动执行上述语句。

### 5.3 迁移与数据初始化顺序

Render 启动时自动执行 Alembic 迁移。迁移成功后，在可访问 `DATABASE_URL` 的环境按顺序运行：

```powershell
cd backend
python ..\scripts\seed_config.py
python ..\scripts\seed_official_admin.py
python ..\scripts\import_planting_area.py
```

顺序说明：

1. `seed_config.py`：初始化苹果品种、等级和县级记录。
2. `seed_official_admin.py`：导入 24 个已核验乡镇和待复核历史村名，不创建报价或边界。
3. `import_planting_area.py`：从 `data/township_planting_area.csv` 导入 24 乡镇苹果园面积。

### 5.4 管理员账号

线上不要使用本地演示密码。管理员账号可通过脚本创建，脚本参数为用户名和强密码：

```powershell
cd backend
python ..\scripts\create_admin.py admin "<16位以上随机强密码>"
```

密码不要写入 Git、日志或前端代码。创建后在前端 `/login` 使用管理员账号登录。

### 5.5 已知业务缺口

当前 `seed_config.py` 只初始化品种和等级，不初始化交易方式。若交易方式表为空，提交报价会返回 422。需要管理员登录后台，在行情配置中新增交易方式；否则公开报价链路无法提交。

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

## 9. 尚未验证项

在用户完成 GitHub / Render / Neon 登录和网页操作前，以下内容无法验证：

- 真实 GitHub 仓库地址、Pages 构建与发布结果。
- Render 服务部署、健康检查、冷启动和环境变量生效情况。
- Neon 连接串、PostGIS 扩展、24 乡镇与面积数据写入结果。
- 管理员登录及五条业务链路的线上端到端截图。
- 交易方式配置是否已补齐；未补齐前提交报价会被后端拒绝。
