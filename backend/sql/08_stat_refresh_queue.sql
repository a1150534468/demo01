-- stat_refresh_queue：统计增量刷新队列
-- 当 order_info 发生变化时，触发器向此表写入待刷新的 (stat_date, base_id)
-- 后端增量任务定期消费此表，重新计算 daily_sales_stat 及相关汇总

CREATE TABLE IF NOT EXISTS stat_refresh_queue (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_date    DATE         NOT NULL,
    base_id      BIGINT       NOT NULL,
    processed    TINYINT(1)  NOT NULL DEFAULT 0,
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME              DEFAULT NULL,
    INDEX idx_processed (processed),
    INDEX idx_stat_date   (stat_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
