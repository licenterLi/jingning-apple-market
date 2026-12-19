# 架构

- `frontend/`：React 18、TypeScript、Vite、React Router、Leaflet/ECharts 依赖，手机优先。所有 API 调用由 `src/api.ts` 统一配置。
- `backend/`：FastAPI REST API、Pydantic 校验、SQLAlchemy 2、Alembic、PostgreSQL/PostGIS。SQLite 仅供本地开发。
- `data/`：行政区划主模板、CSV 模板和 GIS 数据目录。不存放虚构行政区或报价。
- `docs/`：数据治理、接口、部署、隐私、验收及维护文档。

生产数据库使用 Alembic 执行迁移。初始迁移在 PostgreSQL 安装 PostGIS，并在 villages 表保留 4326 几何列；非 PostgreSQL 本地数据库跳过空间扩展。地图瓦片、边界 GeoJSON 需另行提供可信来源；地图样式不能替代边界数据。

安全边界：服务端保存 JWT 密钥和数据库连接串；密码以 Argon2 哈希保存，不收集手机号或短信验证码；认证令牌会关联可撤销的会话记录。管理员角色单独校验，重要审核动作写入审计记录。
