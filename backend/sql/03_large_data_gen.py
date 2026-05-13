#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
千万级测试数据生成脚本
=======================
目标数量（可在 CONFIG 中调整）：
  base_info       : 1,000,000 条  (基础数据，每条关联多笔报价/订单)
  quote_info      : 3,000,000 条  (平均每个 base 3 笔报价)
  order_info      : 10,000,000 条 (平均每个 base 10 笔订单)

ID 策略：
  Snowflake 简化版 = 时间戳(ms) * 1_000_000 + 序号  (无需 Java 层)
  避免与已有测试数据 (1761~1765 开头) 冲突，本脚本从 2000 时间段开始

运行方式：
  pip install mysql-connector-python tqdm
  python 03_large_data_gen.py

连接配置：修改下方 DB_CONFIG
"""

import random
import string
import time
import datetime
import sys

try:
    import mysql.connector
    from tqdm import tqdm
except ImportError:
    print("缺少依赖，请先执行：pip install mysql-connector-python tqdm")
    sys.exit(1)

# ============================================================
# ★ 数据库连接配置（按实际修改）
# ============================================================
DB_CONFIG = {
    "host":     "127.0.0.1",
    "port":     3306,
    "user":     "root",
    "password": "a1150534468",          # ← 改成你的 MySQL 密码
    "database": "demo01",
    "charset":  "utf8mb4",
    "autocommit": False,
    "connect_timeout": 30,
}

# ============================================================
# ★ 数据量配置
# ============================================================
CONFIG = {
    "base_info_count":  1_000_000,   # base_info 插入条数
    "quotes_per_base":  3,           # 每条 base 生成的报价数
    "orders_per_base":  10,          # 每条 base 生成的订单数
    "batch_size":       1_000,       # 每次 INSERT 行数（建议 500~2000）
    "commit_every":     10_000,      # 每多少行 COMMIT 一次
    "date_start":       datetime.date(2020, 1, 1),
    "date_end":         datetime.date(2025, 12, 31),
}

# ============================================================
# 固定种子数据（与 02_test_data.sql 保持一致）
# ============================================================
PUBLISHER_IDS = [
    1761000000000000001, 1761000000000000002, 1761000000000000003,
    1761000000000000004, 1761000000000000005, 1761000000000000006,
    1761000000000000007, 1761000000000000008, 1761000000000000009,
    1761000000000000010,
]
MEMBER_IDS = [
    1761000000000000011, 1761000000000000012, 1761000000000000013,
]
SUPPLIER_IDS = [
    1761000000000000014, 1761000000000000015, 1761000000000000016,
]

BRANDS_MODELS = [
    ("华为", ["Mate 60 Pro", "P60", "Pura 70", "Nova 12"]),
    ("苹果", ["iPhone 15 Pro", "iPhone 14", "iPhone 13"]),
    ("小米", ["14 Pro", "13 Ultra", "Redmi Note 13"]),
    ("OPPO", ["Find X7", "Reno 11", "A78"]),
    ("vivo", ["X100 Pro", "S18 Pro", "Y78"]),
    ("三星", ["S24 Ultra", "Galaxy A55", "Galaxy Z Fold5"]),
    ("联想", ["ThinkPad X1", "Legion Y9000", "IdeaPad 5"]),
    ("戴尔", ["XPS 15", "Inspiron 15", "Alienware m16"]),
    ("惠普", ["EliteBook", "Omen 16", "Pavilion 15"]),
    ("华硕", ["ROG Zephyrus", "ZenBook 14", "TUF Gaming"]),
    ("索尼", ["WH-1000XM5", "LinkBuds S", "Xperia 1 V"]),
]

ORDER_STATUSES = ["NORMAL", "NORMAL", "NORMAL", "NORMAL", "NORMAL",
                  "CANCELLED", "CLOSED"]
PAY_STATUSES   = ["PAID", "PAID", "PAID", "PAID", "UNPAID",
                  "REFUNDING", "REFUNDED"]
REFUND_MAP = {
    ("NORMAL",    "PAID"):      [None, None, None, None, "REFUNDING", "REFUNDED"],
    ("NORMAL",    "REFUNDING"): ["REFUNDING"],
    ("NORMAL",    "REFUNDED"):  ["REFUNDED"],
    ("CANCELLED", "UNPAID"):    [None],
    ("CLOSED",    "UNPAID"):    [None],
    ("NORMAL",    "UNPAID"):    [None],
}

# ============================================================
# ID 生成器（简化 Snowflake）
# ============================================================
_id_counter = 0

def next_id(base_ts_ms: int = 2_000_000_000_000) -> int:
    """生成唯一 64-bit ID，格式：base_ts_ms * 1_000_000 + 自增序号"""
    global _id_counter
    _id_counter += 1
    return base_ts_ms * 1_000_000 + _id_counter

# ============================================================
# 工具函数
# ============================================================
def rand_datetime(start: datetime.date, end: datetime.date) -> str:
    delta = (end - start).days
    d = start + datetime.timedelta(days=random.randint(0, delta))
    h, m, s = random.randint(8, 20), random.randint(0, 59), random.randint(0, 59)
    return f"{d} {h:02d}:{m:02d}:{s:02d}"

def rand_price() -> int:
    """随机单价（分），模拟 99 ~ 19999 元"""
    choices = [9900, 19900, 29900, 49900, 99900, 199900, 299900,
               399900, 499900, 699900, 999900, 1399900, 1699900, 1999900]
    return random.choice(choices)

def rand_freight() -> int:
    return random.choice([0, 0, 0, 500, 1000, 1500, 2000])

def rand_brand_model():
    brand, models = random.choice(BRANDS_MODELS)
    return brand, random.choice(models)

def rand_order_status():
    os_ = random.choice(ORDER_STATUSES)
    ps_ = random.choice(PAY_STATUSES)
    # 修正非法组合
    if os_ == "NORMAL" and ps_ == "UNPAID":
        ps_ = "PAID"
    if os_ in ("CANCELLED", "CLOSED") and ps_ == "PAID":
        os_ = "NORMAL"
    rs_choices = REFUND_MAP.get((os_, ps_), [None])
    rs_ = random.choice(rs_choices)
    return os_, ps_, rs_

def sql_val(v):
    if v is None:
        return "NULL"
    return f"'{v}'"

# ============================================================
# 批量插入辅助
# ============================================================
def batch_insert(cursor, sql_prefix: str, rows: list):
    if not rows:
        return
    values_str = ",".join(rows)
    cursor.execute(sql_prefix + values_str)

# ============================================================
# 主生成流程
# ============================================================
def generate(conn):
    cursor = conn.cursor()

    # 关闭索引检查加速插入（可选，需要 SUPER 权限）
    try:
        cursor.execute("SET foreign_key_checks = 0;")
        cursor.execute("SET unique_checks = 0;")
        cursor.execute("SET sql_log_bin = 0;")
    except Exception:
        pass  # 权限不足时跳过

    base_count     = CONFIG["base_info_count"]
    quotes_per     = CONFIG["quotes_per_base"]
    orders_per     = CONFIG["orders_per_base"]
    batch          = CONFIG["batch_size"]
    commit_every   = CONFIG["commit_every"]
    date_start     = CONFIG["date_start"]
    date_end       = CONFIG["date_end"]

    total_quotes   = base_count * quotes_per
    total_orders   = base_count * orders_per

    print(f"\n{'='*60}")
    print(f"  目标数量：")
    print(f"    base_info  : {base_count:>12,} 条")
    print(f"    quote_info : {total_quotes:>12,} 条")
    print(f"    order_info : {total_orders:>12,} 条")
    print(f"  批次大小   : {batch:>12,} 行/次")
    print(f"  提交间隔   : {commit_every:>12,} 行/COMMIT")
    print(f"{'='*60}\n")

    # --------------------------------------------------------
    # 1. 生成 base_info
    # --------------------------------------------------------
    print("▶ 正在生成 base_info ...")
    base_ids   = []       # 存所有 base_id 供后续使用（百万量级，约8MB）
    base_pub   = {}       # base_id -> publisher_id 映射
    buf        = []
    committed  = 0
    t0         = time.time()

    prefix_base = ("INSERT INTO `base_info` "
                   "(id, publish_time, member_id, publisher_id, brand, model, description, status) VALUES ")

    with tqdm(total=base_count, unit="行", ncols=80) as pbar:
        for i in range(base_count):
            bid   = next_id()
            pub   = random.choice(PUBLISHER_IDS)
            mem   = random.choice(MEMBER_IDS)
            brand, model = rand_brand_model()
            ptime = rand_datetime(date_start, date_end)

            base_ids.append(bid)
            base_pub[bid] = pub

            buf.append(
                f"({bid},'{ptime}',{mem},{pub},'{brand}','{model}','测试商品描述',1)"
            )

            if len(buf) >= batch:
                batch_insert(cursor, prefix_base, buf)
                buf.clear()
                committed += batch
                if committed % commit_every == 0:
                    conn.commit()
                pbar.update(batch)

        if buf:
            batch_insert(cursor, prefix_base, buf)
            conn.commit()
            pbar.update(len(buf))
            buf.clear()

    conn.commit()
    print(f"  ✓ base_info 完成，耗时 {time.time()-t0:.1f}s\n")

    # --------------------------------------------------------
    # 2. 生成 quote_info
    # --------------------------------------------------------
    print("▶ 正在生成 quote_info ...")
    # quote_id 对照表：base_id -> [quote_id, ...]
    base_quotes = {}
    buf       = []
    committed = 0
    t0        = time.time()

    prefix_quote = ("INSERT INTO `quote_info` "
                    "(id, base_id, supplier_id, is_abandoned, quote_time, expire_time, unit_price, freight) VALUES ")

    with tqdm(total=total_quotes, unit="行", ncols=80) as pbar:
        for bid in base_ids:
            qids = []
            for _ in range(quotes_per):
                qid      = next_id()
                sup      = random.choice(SUPPLIER_IDS)
                abandoned= random.choices([0, 1], weights=[9, 1])[0]
                qt       = rand_datetime(date_start, date_end)
                # expire 在 quote_time 后 30 天
                et_dt    = datetime.datetime.strptime(qt, "%Y-%m-%d %H:%M:%S") + datetime.timedelta(days=30)
                et       = et_dt.strftime("%Y-%m-%d %H:%M:%S")
                uprice   = rand_price()
                freight  = rand_freight()

                qids.append(qid)
                buf.append(
                    f"({qid},{bid},{sup},{abandoned},'{qt}','{et}',{uprice},{freight})"
                )

                if len(buf) >= batch:
                    batch_insert(cursor, prefix_quote, buf)
                    buf.clear()
                    committed += batch
                    if committed % commit_every == 0:
                        conn.commit()
                    pbar.update(batch)

            base_quotes[bid] = qids

        if buf:
            batch_insert(cursor, prefix_quote, buf)
            conn.commit()
            pbar.update(len(buf))
            buf.clear()

    conn.commit()
    print(f"  ✓ quote_info 完成，耗时 {time.time()-t0:.1f}s\n")

    # --------------------------------------------------------
    # 3. 生成 order_info
    # --------------------------------------------------------
    print("▶ 正在生成 order_info ...")
    buf       = []
    committed = 0
    t0        = time.time()
    order_seq = 0   # 用于生成唯一订单号

    prefix_order = ("INSERT INTO `order_info` "
                    "(id, order_no, base_id, quote_id, quantity, total_amount, "
                    "order_time, order_status, pay_status, refund_status) VALUES ")

    with tqdm(total=total_orders, unit="行", ncols=80) as pbar:
        for bid in base_ids:
            qids = base_quotes[bid]
            for _ in range(orders_per):
                order_seq += 1
                oid      = next_id()
                order_no = f"GEN{order_seq:015d}"
                qid      = random.choice(qids)
                qty      = random.randint(1, 3)
                amount   = rand_price() * qty
                ot       = rand_datetime(date_start, date_end)
                os_, ps_, rs_ = rand_order_status()

                buf.append(
                    f"({oid},'{order_no}',{bid},{qid},{qty},{amount},"
                    f"'{ot}','{os_}','{ps_}',{sql_val(rs_)})"
                )

                if len(buf) >= batch:
                    batch_insert(cursor, prefix_order, buf)
                    buf.clear()
                    committed += batch
                    if committed % commit_every == 0:
                        conn.commit()
                    pbar.update(batch)

        if buf:
            batch_insert(cursor, prefix_order, buf)
            conn.commit()
            pbar.update(len(buf))
            buf.clear()

    conn.commit()
    print(f"  ✓ order_info 完成，耗时 {time.time()-t0:.1f}s\n")

    # --------------------------------------------------------
    # 4. 生成 daily_sales_stat（按 order_info 聚合，此处直接生成近似值）
    # --------------------------------------------------------
    print("▶ 正在生成 daily_sales_stat ...")
    buf      = []
    stat_ids = set()
    t0       = time.time()

    prefix_daily = ("INSERT IGNORE INTO `daily_sales_stat` "
                    "(id, stat_date, base_id, publisher_id, order_count, total_amount) VALUES ")

    # 为每个 base 随机生成几天的统计
    with tqdm(total=base_count, unit="base", ncols=80) as pbar:
        for bid in base_ids:
            pub   = base_pub[bid]
            days  = random.randint(1, 30)
            for _ in range(days):
                d     = date_start + datetime.timedelta(
                    days=random.randint(0, (date_end - date_start).days))
                cnt   = random.randint(1, 20)
                amt   = rand_price() * cnt
                sid   = next_id()
                buf.append(f"({sid},'{d}',{bid},{pub},{cnt},{amt})")

            if len(buf) >= batch:
                batch_insert(cursor, prefix_daily, buf)
                conn.commit()
                buf.clear()
            pbar.update(1)

        if buf:
            batch_insert(cursor, prefix_daily, buf)
            conn.commit()
            buf.clear()

    print(f"  ✓ daily_sales_stat 完成，耗时 {time.time()-t0:.1f}s\n")

    # --------------------------------------------------------
    # 5. 生成 monthly_publisher_stat
    # --------------------------------------------------------
    print("▶ 正在生成 monthly_publisher_stat ...")
    buf = []
    t0  = time.time()

    prefix_monthly = ("INSERT IGNORE INTO `monthly_publisher_stat` "
                      "(id, stat_month, publisher_id, order_count, total_amount) VALUES ")

    cur_year  = date_start.year
    end_year  = date_end.year
    months    = []
    y, m = cur_year, 1
    while (y, m) <= (end_year, 12):
        months.append(f"{y}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1

    for pub in PUBLISHER_IDS:
        for mon in months:
            cnt = random.randint(0, 5000)
            amt = rand_price() * cnt
            sid = next_id()
            buf.append(f"({sid},'{mon}',{pub},{cnt},{amt})")

    random.shuffle(buf)
    for i in range(0, len(buf), batch):
        chunk = buf[i:i+batch]
        batch_insert(cursor, prefix_monthly, chunk)
        conn.commit()

    print(f"  ✓ monthly_publisher_stat 完成，耗时 {time.time()-t0:.1f}s\n")

    # 恢复检查
    try:
        cursor.execute("SET foreign_key_checks = 1;")
        cursor.execute("SET unique_checks = 1;")
    except Exception:
        pass

    cursor.close()

# ============================================================
# 入口
# ============================================================
if __name__ == "__main__":
    print("连接数据库中...")
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
    except Exception as e:
        print(f"[错误] 数据库连接失败: {e}")
        print("请检查 DB_CONFIG 中的连接信息是否正确。")
        sys.exit(1)

    print(f"  连接成功！服务器: {DB_CONFIG['host']}:{DB_CONFIG['port']}")

    try:
        generate(conn)
        print("=" * 60)
        print("  🎉 全部数据生成完毕！")
        print("=" * 60)
    except KeyboardInterrupt:
        print("\n[中断] 用户手动停止，已提交的数据已保存。")
    except Exception as e:
        print(f"\n[错误] {e}")
        conn.rollback()
        raise
    finally:
        conn.close()
