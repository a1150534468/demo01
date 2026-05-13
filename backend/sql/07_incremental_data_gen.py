#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增量数据补录脚本
================
从数据库最新日期之后开始，补录到今天（或指定截止日期）的数据。

运行方式：
  python 07_incremental_data_gen.py

特点：
  - 自动检测各表最新日期
  - 跳过已有数据，只补新增
  - 使用 INSERT IGNORE 避免重复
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
# 数据库连接配置
# ============================================================
DB_CONFIG = {
    "host":     "127.0.0.1",
    "port":     3306,
    "user":     "root",
    "password": "a1150534468",
    "database": "demo01",
    "charset":  "utf8mb4",
    "autocommit": False,
    "connect_timeout": 30,
}

# ============================================================
# 配置
# ============================================================
CONFIG = {
    "batch_size":       1_000,
    "commit_every":     10_000,
    "end_date":         datetime.date(2026, 5, 13),  # 截止日期
    "bases_per_day":    6_200,   # 每天新增的 base 数量（与2020-2025年体量一致）
    "quotes_per_base":  3,       # 每条 base 的报价数
    "orders_per_base":  10,      # 每条 base 的订单数
}

# ============================================================
# 固定种子数据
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
# ID 生成器
# ============================================================
_id_counter = 0

def next_id(base_ts_ms: int = 2_026_000_000_000) -> int:
    """生成唯一 64-bit ID，2026年时间段"""
    global _id_counter
    _id_counter += 1
    return base_ts_ms * 1_000_000 + _id_counter

# ============================================================
# 工具函数
# ============================================================
def rand_datetime(start: datetime.date, end: datetime.date) -> str:
    delta = (end - start).days
    if delta < 0:
        delta = 0
    d = start + datetime.timedelta(days=random.randint(0, delta))
    h, m, s = random.randint(8, 20), random.randint(0, 59), random.randint(0, 59)
    return f"{d} {h:02d}:{m:02d}:{s:02d}"

def rand_price() -> int:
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

def batch_insert(cursor, sql_prefix: str, rows: list):
    if not rows:
        return
    values_str = ",".join(rows)
    cursor.execute(sql_prefix + values_str)

# ============================================================
# 获取各表最新日期
# ============================================================
def get_latest_dates(conn):
    """获取各表的最新日期"""
    cursor = conn.cursor()
    dates = {}

    # base_info
    cursor.execute("SELECT MAX(publish_time) FROM base_info")
    row = cursor.fetchone()
    dates['base_info'] = row[0] if row and row[0] else datetime.date(2025, 12, 31)

    # order_info
    cursor.execute("SELECT MAX(order_time) FROM order_info")
    row = cursor.fetchone()
    dates['order_info'] = row[0] if row and row[0] else datetime.date(2025, 12, 31)

    # daily_sales_stat
    cursor.execute("SELECT MAX(stat_date) FROM daily_sales_stat")
    row = cursor.fetchone()
    dates['daily_sales_stat'] = row[0] if row and row[0] else datetime.date(2025, 12, 31)

    cursor.close()
    return dates

# ============================================================
# 主生成流程
# ============================================================
def generate(conn):
    cursor = conn.cursor(dictionary=True)

    # 关闭索引检查加速插入
    try:
        cursor.execute("SET foreign_key_checks = 0;")
        cursor.execute("SET unique_checks = 0;")
        cursor.execute("SET sql_log_bin = 0;")
    except Exception:
        pass

    # 获取最新日期
    latest = get_latest_dates(conn)
    start_date = latest['base_info'].date() if hasattr(latest['base_info'], 'date') else latest['base_info']
    start_date = start_date + datetime.timedelta(days=1)  # 从下一天开始

    end_date = CONFIG["end_date"]
    days = (end_date - start_date).days + 1

    if days <= 0:
        print(f"\n数据已是最新的，无需补录！")
        print(f"  最新日期: {start_date - datetime.timedelta(days=1)}")
        print(f"  截止日期: {end_date}")
        return

    print(f"\n{'='*60}")
    print(f"  增量数据补录")
    print(f"  开始日期: {start_date}")
    print(f"  截止日期: {end_date}")
    print(f"  共需补录: {days} 天")
    print(f"{'='*60}\n")

    batch       = CONFIG["batch_size"]
    commit_every= CONFIG["commit_every"]
    bases_per_day = CONFIG["bases_per_day"]
    quotes_per    = CONFIG["quotes_per_base"]
    orders_per    = CONFIG["orders_per_base"]

    total_bases = days * bases_per_day
    total_quotes = total_bases * quotes_per
    total_orders = total_bases * orders_per

    print(f"  预计新增:")
    print(f"    base_info  : {total_bases:>10,} 条")
    print(f"    quote_info : {total_quotes:>10,} 条")
    print(f"    order_info : {total_orders:>10,} 条")
    print()

    # --------------------------------------------------------
    # 1. 生成 base_info
    # --------------------------------------------------------
    print("▶ 正在生成 base_info ...")
    base_ids   = []
    base_pub   = {}
    buf        = []
    committed  = 0
    t0         = time.time()

    prefix_base = ("INSERT IGNORE INTO `base_info` "
                   "(id, publish_time, member_id, publisher_id, brand, model, description, status) VALUES ")

    with tqdm(total=total_bases, unit="行", ncols=80) as pbar:
        for day_offset in range(days):
            current_date = start_date + datetime.timedelta(days=day_offset)
            for _ in range(bases_per_day):
                bid   = next_id()
                pub   = random.choice(PUBLISHER_IDS)
                mem   = random.choice(MEMBER_IDS)
                brand, model = rand_brand_model()
                ptime = rand_datetime(current_date, current_date)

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
    base_quotes = {}
    buf       = []
    committed = 0
    t0        = time.time()

    prefix_quote = ("INSERT IGNORE INTO `quote_info` "
                    "(id, base_id, supplier_id, is_abandoned, quote_time, expire_time, unit_price, freight) VALUES ")

    with tqdm(total=total_quotes, unit="行", ncols=80) as pbar:
        for bid in base_ids:
            qids = []
            day_idx = random.randint(0, days - 1) if days > 0 else 0
            qdate = start_date + datetime.timedelta(days=day_idx)
            for _ in range(quotes_per):
                qid      = next_id()
                sup      = random.choice(SUPPLIER_IDS)
                abandoned= random.choices([0, 1], weights=[9, 1])[0]
                qt       = rand_datetime(qdate, qdate)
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
    order_seq = int(time.time() * 1000) % 100_000_000  # 随机起始序号

    prefix_order = ("INSERT IGNORE INTO `order_info` "
                    "(id, order_no, base_id, quote_id, quantity, total_amount, "
                    "order_time, order_status, pay_status, refund_status) VALUES ")

    with tqdm(total=total_orders, unit="行", ncols=80) as pbar:
        for bid in base_ids:
            qids = base_quotes[bid]
            day_idx = random.randint(0, days - 1) if days > 0 else 0
            odate = start_date + datetime.timedelta(days=day_idx)
            for _ in range(orders_per):
                order_seq += 1
                oid      = next_id()
                order_no = f"INC{order_seq:015d}"
                qid      = random.choice(qids)
                qty      = random.randint(1, 3)
                amount   = rand_price() * qty
                ot       = rand_datetime(odate, odate)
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
    # 4. 生成 daily_sales_stat
    # --------------------------------------------------------
    print("▶ 正在生成 daily_sales_stat ...")
    buf      = []
    t0       = time.time()

    prefix_daily = ("INSERT IGNORE INTO `daily_sales_stat` "
                    "(id, stat_date, base_id, publisher_id, order_count, total_amount) VALUES ")

    with tqdm(total=total_bases, unit="base", ncols=80) as pbar:
        for bid in base_ids:
            pub   = base_pub[bid]
            day_offset = random.randint(0, days - 1) if days > 0 else 0
            d     = start_date + datetime.timedelta(days=day_offset)
            cnt   = random.randint(1, 10)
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

    print("=" * 60)
    print("  ✓ 2026年日数据生成完毕！")
    print("  请重启后端后，执行定时任务汇总月度和年度数据：")
    print("    curl -X POST 'http://localhost:8085/api/job/run?statDate=2026-05-13'")
    print("=" * 60)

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
        print("  🎉 增量数据补录完毕！")
        print("=" * 60)
    except KeyboardInterrupt:
        print("\n[中断] 用户手动停止，已提交的数据已保存。")
    except Exception as e:
        print(f"\n[错误] {e}")
        conn.rollback()
        raise
    finally:
        conn.close()
