#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度统计表重建脚本
==================
步骤：
  1. 清空 monthly_publisher_stat（删除随机生成的假数据）
  2. 查询 daily_sales_stat 中实际存在的所有月份
  3. 对每个月份，取该月第一个有数据的日期，调 POST /api/job/run?statDate=xxx
     → 后端 StatJobService.runForDate() 会：
         a. upsertDailyStat（当天日统计，UPSERT daily_sales_stat）
         b. upsertMonthlyPublisherStat（当月月统计，聚合 daily_sales_stat → monthly_publisher_stat）
  4. 输出执行结果摘要

注意：upsertMonthlyPublisherStat 是对整个月 daily_sales_stat 做聚合，
      所以每个月只需调一次即可全量刷新该月月度数据。
"""

import sys
import time
import urllib.request
import urllib.error
import json

try:
    import mysql.connector
    from tqdm import tqdm
except ImportError:
    print("缺少依赖，请先执行：pip3 install mysql-connector-python tqdm")
    sys.exit(1)

# ============================================================
# 配置
# ============================================================
DB_CONFIG = {
    "host":     "127.0.0.1",
    "port":     3306,
    "user":     "root",
    "password": "a1150534468",
    "database": "demo01",
    "charset":  "utf8mb4",
}

API_BASE = "http://localhost:8080"

# ============================================================
# 工具：调 POST 接口
# ============================================================
def call_run_api(stat_date: str) -> dict:
    url = f"{API_BASE}/api/job/run?statDate={stat_date}"
    req = urllib.request.Request(url, method="POST")
    req.add_header("Content-Length", "0")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body)
    except urllib.error.HTTPError as e:
        return {"code": e.code, "message": e.read().decode("utf-8")}
    except Exception as e:
        return {"code": -1, "message": str(e)}

# ============================================================
# 主流程
# ============================================================
def main():
    print("连接数据库...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # ── 1. 清空旧随机数据 ──
    print("\n[1/3] 清空 monthly_publisher_stat 旧数据...")
    cursor.execute("DELETE FROM monthly_publisher_stat")
    conn.commit()
    print(f"  已清空 {cursor.rowcount} 条旧数据")

    # ── 2. 查询每个月份 + 该月第一个有记录的日期 ──
    print("\n[2/3] 查询 daily_sales_stat 中的月份列表...")
    cursor.execute("""
        SELECT
            DATE_FORMAT(stat_date, '%Y-%m') AS stat_month,
            MIN(stat_date)                  AS sample_date
        FROM daily_sales_stat
        GROUP BY DATE_FORMAT(stat_date, '%Y-%m')
        ORDER BY stat_month
    """)
    months = cursor.fetchall()   # [(stat_month, sample_date), ...]
    cursor.close()
    conn.close()

    print(f"  共找到 {len(months)} 个月份，范围：{months[0][0]} ~ {months[-1][0]}")

    # ── 3. 逐月调接口 ──
    print(f"\n[3/3] 逐月调 POST /api/job/run 重建月度统计...\n")

    ok_count  = 0
    err_count = 0
    errors    = []

    with tqdm(months, unit="月", ncols=80) as pbar:
        for stat_month, sample_date in months:
            date_str = sample_date.strftime("%Y-%m-%d") if hasattr(sample_date, "strftime") else str(sample_date)
            resp = call_run_api(date_str)

            if resp.get("code") == 200:
                ok_count += 1
            else:
                err_count += 1
                errors.append((stat_month, date_str, resp))

            pbar.set_postfix({"月份": stat_month, "状态": "✓" if resp.get("code") == 200 else "✗"})
            pbar.update(1)

    # ── 汇总 ──
    print(f"\n{'='*50}")
    print(f"  完成！成功 {ok_count} 个月，失败 {err_count} 个月")

    if errors:
        print("\n  失败明细：")
        for month, date, resp in errors:
            print(f"    {month} (date={date}): {resp}")

    # ── 验证结果 ──
    print("\n  验证 monthly_publisher_stat...")
    conn2 = mysql.connector.connect(**DB_CONFIG)
    c2 = conn2.cursor()
    c2.execute("""
        SELECT
            COUNT(*)                  AS total_rows,
            COUNT(DISTINCT stat_month) AS months,
            COUNT(DISTINCT publisher_id) AS publishers,
            MIN(stat_month)           AS min_month,
            MAX(stat_month)           AS max_month
        FROM monthly_publisher_stat
    """)
    row = c2.fetchone()
    print(f"    总行数: {row[0]:,}")
    print(f"    月份数: {row[1]}")
    print(f"    发布人数: {row[2]}")
    print(f"    月份范围: {row[3]} ~ {row[4]}")

    # 抽样对比
    print("\n  抽样对比（取 2024-01 月数据）:")
    c2.execute("""
        SELECT publisher_id, order_count, total_amount
        FROM monthly_publisher_stat
        WHERE stat_month = '2024-01'
        ORDER BY total_amount DESC
        LIMIT 5
    """)
    rows = c2.fetchall()
    if rows:
        print(f"    {'publisher_id':<22} {'order_count':>12} {'total_amount(分)':>18}")
        print(f"    {'-'*54}")
        for r in rows:
            print(f"    {r[0]:<22} {r[1]:>12,} {r[2]:>18,}")
    else:
        print("    （2024-01 无数据）")

    c2.close()
    conn2.close()
    print(f"\n{'='*50}")
    print("  月度统计重建完成！")

if __name__ == "__main__":
    main()
