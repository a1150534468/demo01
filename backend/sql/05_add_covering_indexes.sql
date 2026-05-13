-- ============================================================
-- 05_add_covering_indexes.sql
-- 性能优化：为 daily_sales_stat 添加覆盖索引
-- ============================================================
USE demo01;

-- 索引1：支撑按日期范围 + base_id 分组查询（top100 / brand / kpi 主查询）
-- 覆盖列：stat_date, base_id, publisher_id, order_count, total_amount
-- 效果：top100/brand/kpi 的全表扫描改为纯索引范围扫描，无需回表
CREATE INDEX idx_cover_stat_date
    ON daily_sales_stat (stat_date, base_id, publisher_id, order_count, total_amount);

-- 索引2：支撑月度发布人统计查询（monthly_publisher_stat 聚合用）
CREATE INDEX idx_cover_monthly
    ON daily_sales_stat (stat_date, publisher_id, order_count, total_amount);
