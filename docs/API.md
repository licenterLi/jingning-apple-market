# API 摘要

基础路径 `/api/v1`，交互式 API 文档在后端启动后访问 `/docs`。

- `GET /health`
- 行政区：`GET /areas/counties`、`/areas/townships`、`/areas/villages`、`/areas/townships/{id}/villages`、`/areas/villages/{id}`（只返回 verified）；`GET /areas/geojson?level=county|townships|villages`
- 配置：`GET /options`；管理员可用 `POST /admin/options/transaction-types|varieties|grades` 和 `PATCH /admin/options/{kind}/{id}` 管理选择项，配置变更必须附原因
- 认证：`POST /auth/register`、`POST /auth/login`、`POST /auth/logout`
- 报价：`POST /quotes`、`GET /quotes`、`GET /quotes/{id}`、`GET /users/me/quotes`
- 统计：`GET /statistics/overview|county|townships|villages|trends|ranking`；筛选 `start_date`、`end_date`、`transaction_type_id`、`variety_id`、`grade_id`、`township_id`、`village_id`
- 管理：`GET /admin/quotes`；`POST /admin/quotes/{id}/approve|flag|suspend|reject`；`GET /admin/audit-logs`；`POST /admin/areas/import`、`POST /admin/areas/import-file`、`POST /admin/areas/import-geojson`；`POST /admin/areas/{township|village}/{id}/verify`；`GET /admin/areas`、`GET /admin/areas/quality`；`GET /admin/options`、`POST /admin/options/{kind}`、`PATCH /admin/options/{kind}/{id}`

注册和登录请求均接受 `{ "username": "账号", "password": "密码" }`。账号 3–80 位，密码至少 6 位；密码使用 Argon2 哈希存储。普通注册只获得 user 角色。管理路由要求 Bearer JWT 且用户拥有 admin 角色，管理员角色由数据库维护。审核动作都要求至少 3 字原因。报价创建需登录且引用的行政区、交易方式、品种和等级必须有效。

报价响应永不包含手机号。金额字段以分为单位。样本不足 3 条时 `reference_price_fen` 为 null；`quote_count` 是状态/时间筛选后的原始报价条数，`effective_quote_count` 是同用户去重后用于统计的样本数。趋势空数据返回空 items，不插入合成样本。
