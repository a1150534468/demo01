-- ============================================================
-- 统计增量刷新方案：队列表 + 触发器
-- ============================================================

-- 1. 队列表：记录需要刷新统计的 (stat_date, base_id)
CREATE TABLE IF NOT EXISTS stat_refresh_queue (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    stat_date    DATE         NOT NULL,
    base_id      BIGINT       NOT NULL,
    processed    TINYINT(1)  NOT NULL DEFAULT 0  COMMENT '0=待处理 1=已处理',
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME              DEFAULT NULL,
    UNIQUE KEY uk_date_base (stat_date, base_id, processed),
    INDEX idx_processed (processed),
    INDEX idx_stat_date  (stat_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DELIMITER $$

-- 2. AFTER INSERT 触发器：新订单写入时，标记对应日期+base需要刷新
CREATE TRIGGER trg_order_insert_refresh
AFTER INSERT ON order_info
FOR EACH ROW
BEGIN
    INSERT IGNORE INTO stat_refresh_queue (stat_date, base_id)
    VALUES (DATE(NEW.order_time), NEW.base_id);
END$$

-- 3. AFTER UPDATE 触发器：订单状态变化时，标记旧值和新值都需要刷新
CREATE TRIGGER trg_order_update_refresh
AFTER UPDATE ON order_info
FOR EACH ROW
BEGIN
    -- 如果 order_time 或 base_id 或关键状态字段发生变化，都要刷新
    IF (OLD.order_time   <=> NEW.order_time)  = 0
    OR (OLD.base_id      <=> NEW.base_id)     = 0
    OR (OLD.order_status  <=> NEW.order_status) = 0
    OR (OLD.pay_status   <=> NEW.pay_status)  = 0
    OR (OLD.refund_status <=> NEW.refund_status) = 0
    THEN
        -- 旧数据对应的日期+base
        INSERT IGNORE INTO stat_refresh_queue (stat_date, base_id)
        VALUES (DATE(OLD.order_time), OLD.base_id);
        -- 新数据对应的日期+base（如果和旧的不同）
        INSERT IGNORE INTO stat_refresh_queue (stat_date, base_id)
        VALUES (DATE(NEW.order_time), NEW.base_id);
    END IF;
END$$

-- 4. AFTER DELETE 触发器：订单删除时，标记对应日期+base需要刷新
CREATE TRIGGER trg_order_delete_refresh
AFTER DELETE ON order_info
FOR EACH ROW
BEGIN
    INSERT IGNORE INTO stat_refresh_queue (stat_date, base_id)
    VALUES (DATE(OLD.order_time), OLD.base_id);
END$$

DELIMITER ;
