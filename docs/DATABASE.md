# 数据库

核心表包含 counties、townships、villages、village_aliases、administrative_sources、administrative_changes、users、user_roles、user_permissions、user_sessions、verification_codes、transaction_types、apple_varieties、apple_grades、apple_quotes、quote_audit_logs、admin_action_logs、statistics_snapshots 和 system_settings。报价金额使用整数分，行政区和用户采用稳定 UUID；外键保留历史关系。

PostgreSQL 部署需启用 PostGIS。县、乡镇和村界几何列采用 EPSG:4326，并使用 GIST 索引；`geometry_json` 供交换和审查。边界为空时允许保存 NULL。生产初始化/升级使用 `alembic upgrade head`，回退前须备份。

报价状态：pending、approved、flagged、suspended、rejected、expired。公开报价查询允许 approved/flagged；统计排除 suspended/rejected/expired 以及过期记录。审计日志保存旧状态、新状态、管理员和原因。
