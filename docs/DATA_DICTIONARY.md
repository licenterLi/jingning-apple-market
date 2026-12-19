# 数据字典摘要

| 表 | 说明 | 关键字段 |
|---|---|---|
| counties | 县级项目/行政区 | code、name、status、source_id、geometry |
| townships | 乡镇/街道 | county_id、code、name、type、status、source_id、geometry、planting_area_mu（苹果园面积，亩） |
| villages | 行政村 | township_id、code、name、status、source_id、longitude、latitude、geometry |
| village_aliases | 村庄别名 | village_id、alias_name、alias_type、source_id |
| administrative_sources | 数据来源 | source_name、source_url、publication_date、collection_date、verification_status |
| administrative_changes | 行政区/几何变更历史 | area_type、area_id、old_name、new_name、change_type、effective_date、source_id |
| users / user_roles / user_permissions | 用户和 RBAC 角色权限 | username、password_hash、role、permission |
| user_sessions | 登录会话 | token_jti、expires_at、revoked |
| transaction_types / apple_varieties / apple_grades | 可配置行情选项 | name、is_active |
| apple_quotes | 原始报价记录 | county_id、township_id、village_id、price_fen、quote_date、audit_status、expires_at |
| quote_audit_logs | 报价状态流转 | quote_id、actor_id、old_status、new_status、reason、created_at |
| admin_action_logs | 行政区/系统配置操作 | actor_id、action、entity_type、entity_id、reason、created_at |
| statistics_snapshots | 可选统计缓存快照 | generated_at、filters_json、result_json |
| system_settings | 可调整服务设置 | key、value、updated_at |

`geometry` 仅 PostgreSQL + PostGIS 提供，空间参考系统一为 EPSG:4326。SQLite 本地开发保存 GeoJSON 文本，不提供空间查询能力。金额 `price_fen` 是每斤人民币分整数，不用浮点数参与计算。
