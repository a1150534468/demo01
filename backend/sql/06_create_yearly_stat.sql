-- 年度汇总表（按 base_id + year 聚合）
-- 用于加速年度查询，避免扫描 365 天的每日数据

CREATE TABLE IF NOT EXISTS yearly_sales_stat (
    id          BIGINT       AUTO_INCREMENT PRIMARY KEY,
    stat_year    CHAR(4)      NOT NULL COMMENT '统计年份',
    base_id     BIGINT       NOT NULL COMMENT '车型ID',
    order_count  INT          NOT NULL DEFAULT 0 COMMENT '年度总订单数',
    total_amount BIGINT       NOT NULL DEFAULT 0 COMMENT '年度总销售额（分）',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_year_base (stat_year, base_id),
    INDEX idx_year (stat_year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='年度车型销售汇总表';

-- 使用覆盖索引加速：从 daily_sales_stat 聚合到 yearly_sales_stat
INSERT INTO yearly_sales_stat (stat_year, base_id, order_count, total_amount)
SELECT
    DATE_FORMAT(stat_date, '%Y') AS stat_year,
    base_id,
    SUM(order_count) AS order_count,
    SUM(total_amount) AS total_amount
FROM daily_sales_stat
GROUP BY stat_year, base_id
ON DUPLICATE KEY UPDATE
    order_count = VALUES(order_count),
    total_amount = VALUES(total_amount);
