-- ============================================================
-- 千万级销售统计系统 - 建表 DDL（v2）
-- ID 策略：Snowflake（Java 层生成），MySQL 侧无 AUTO_INCREMENT
-- 金额单位：分（BIGINT）
-- 密码：独立 user_credential 表，BCrypt 加密
-- ============================================================

USE demo01;

-- ------------------------------------------------------------
-- 1. 用户表（不含密码）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `user` (
    `id`         BIGINT       NOT NULL               COMMENT 'Snowflake ID',
    `username`   VARCHAR(64)  NOT NULL               COMMENT '登录账号',
    `real_name`  VARCHAR(64)  NOT NULL               COMMENT '真实姓名',
    `phone`      VARCHAR(20)  DEFAULT NULL           COMMENT '手机号',
    `email`      VARCHAR(128) DEFAULT NULL           COMMENT '邮箱',
    `status`     TINYINT      NOT NULL DEFAULT 1     COMMENT '状态：1-正常 0-禁用',
    `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`),
    INDEX `idx_real_name` (`real_name`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '用户表';


-- ------------------------------------------------------------
-- 2. 用户密码凭证表（BCrypt 加密存储）
--    一个用户对应一条密码记录
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `user_credential` (
    `id`            BIGINT       NOT NULL               COMMENT 'Snowflake ID',
    `user_id`       BIGINT       NOT NULL               COMMENT '关联用户ID',
    `password_hash` VARCHAR(256) NOT NULL               COMMENT 'BCrypt 加密后的密码',
    `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_user_id` (`user_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '用户密码凭证表';


-- ------------------------------------------------------------
-- 3. 基础数据表（千万级）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `base_info` (
    `id`           BIGINT        NOT NULL               COMMENT 'Snowflake ID',
    `publish_time` DATETIME      NOT NULL               COMMENT '发布时间',
    `member_id`    BIGINT        NOT NULL               COMMENT '买家用户ID',
    `publisher_id` BIGINT        NOT NULL               COMMENT '发布人用户ID',
    `brand`        VARCHAR(128)  NOT NULL               COMMENT '品牌',
    `model`        VARCHAR(128)  NOT NULL               COMMENT '型号',
    `description`  TEXT          DEFAULT NULL           COMMENT '描述',
    `images`       TEXT          DEFAULT NULL           COMMENT '图片（JSON数组存储URL）',
    `status`       TINYINT       NOT NULL DEFAULT 1     COMMENT '状态：1-上架 0-下架',
    `created_at`   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    INDEX `idx_publisher`    (`publisher_id`),
    INDEX `idx_member`       (`member_id`),
    INDEX `idx_publish_time` (`publish_time`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '基础数据表';


-- ------------------------------------------------------------
-- 4. 报价表
--    unit_price / freight 单位：分
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `quote_info` (
    `id`           BIGINT   NOT NULL               COMMENT 'Snowflake ID',
    `base_id`      BIGINT   NOT NULL               COMMENT '关联基础数据ID',
    `supplier_id`  BIGINT   NOT NULL               COMMENT '供应商用户ID',
    `is_abandoned` TINYINT  NOT NULL DEFAULT 0     COMMENT '是否放弃报价：1-放弃 0-有效',
    `quote_time`   DATETIME NOT NULL               COMMENT '报价时间',
    `expire_time`  DATETIME NOT NULL               COMMENT '报价有效期',
    `unit_price`   BIGINT   NOT NULL               COMMENT '单价（分）',
    `freight`      BIGINT   NOT NULL DEFAULT 0     COMMENT '运费（分）',
    `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    INDEX `idx_base_id`  (`base_id`),
    INDEX `idx_supplier` (`supplier_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '报价表';


-- ------------------------------------------------------------
-- 5. 订单表
--    total_amount 单位：分
--
-- order_status:  NORMAL / CANCELLED / CLOSED
-- pay_status:    UNPAID / PAID / REFUNDING / REFUNDED
-- refund_status: NULL（无退款） / REFUNDING / REFUNDED / REJECTED
--
-- 正常订单条件：
--   order_status = 'NORMAL'
--   AND pay_status = 'PAID'
--   AND (refund_status IS NULL OR refund_status = '')
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `order_info` (
    `id`            BIGINT      NOT NULL               COMMENT 'Snowflake ID',
    `order_no`      VARCHAR(64) NOT NULL               COMMENT '订单号',
    `base_id`       BIGINT      NOT NULL               COMMENT '关联基础数据ID',
    `quote_id`      BIGINT      NOT NULL               COMMENT '关联报价ID',
    `quantity`      INT         NOT NULL DEFAULT 1     COMMENT '下单数量',
    `total_amount`  BIGINT      NOT NULL               COMMENT '订单总金额（分）',
    `order_time`    DATETIME    NOT NULL               COMMENT '下单时间（统计口径字段）',
    `order_status`  VARCHAR(16) NOT NULL DEFAULT 'NORMAL'
                        COMMENT '订单状态：NORMAL/CANCELLED/CLOSED',
    `pay_status`    VARCHAR(16) NOT NULL DEFAULT 'UNPAID'
                        COMMENT '支付状态：UNPAID/PAID/REFUNDING/REFUNDED',
    `refund_status` VARCHAR(16) DEFAULT NULL
                        COMMENT '退款状态：NULL/REFUNDING/REFUNDED/REJECTED',
    `created_at`    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at`    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_order_no` (`order_no`),
    INDEX `idx_order_time_status` (`order_time`, `order_status`, `pay_status`, `refund_status`),
    INDEX `idx_base_id` (`base_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '订单表';


-- ------------------------------------------------------------
-- 6. 每日销售统计表
--    total_amount 单位：分
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `daily_sales_stat` (
    `id`           BIGINT   NOT NULL               COMMENT 'UUID_SHORT 生成的唯一ID',
    `stat_date`    DATE     NOT NULL               COMMENT '统计日期',
    `base_id`      BIGINT   NOT NULL               COMMENT '基础数据ID',
    `publisher_id` BIGINT   NOT NULL               COMMENT '发布人ID（冗余）',
    `order_count`  INT      NOT NULL DEFAULT 0     COMMENT '当日正常订单数',
    `total_amount` BIGINT   NOT NULL DEFAULT 0     COMMENT '当日销售总金额（分）',
    `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_date_base`      (`stat_date`, `base_id`),
    INDEX `idx_stat_date`          (`stat_date`),
    INDEX `idx_date_publisher`     (`stat_date`, `publisher_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '每日销售统计表';


-- ------------------------------------------------------------
-- 7. 月度发布人销售统计表（趋势图专用）
--    stat_month 格式：'2024-01'
--    total_amount 单位：分
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `monthly_publisher_stat` (
    `id`           BIGINT   NOT NULL               COMMENT 'UUID_SHORT 生成的唯一ID',
    `stat_month`   CHAR(7)  NOT NULL               COMMENT '统计月份，格式：YYYY-MM',
    `publisher_id` BIGINT   NOT NULL               COMMENT '发布人ID',
    `order_count`  INT      NOT NULL DEFAULT 0     COMMENT '当月正常订单数',
    `total_amount` BIGINT   NOT NULL DEFAULT 0     COMMENT '当月销售总金额（分）',
    `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_month_publisher`  (`stat_month`, `publisher_id`),
    INDEX `idx_publisher_month`      (`publisher_id`, `stat_month`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COMMENT = '月度发布人销售统计表';
