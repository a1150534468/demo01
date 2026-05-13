package com.demo.salesstat.mapper;

import org.apache.ibatis.annotations.Param;
import java.util.List;
import java.util.Map;

public interface StatJobMapper {

    /**
     * 统计指定日期的订单数据，UPSERT 到 daily_sales_stat
     */
    int upsertDailyStat(@Param("statDate") String statDate);

    /**
     * 根据指定日期所属月份，从 daily_sales_stat 聚合 UPSERT 到 monthly_publisher_stat
     */
    int upsertMonthlyPublisherStat(@Param("statMonth") String statMonth);

    /**
     * 根据指定日期所属年份，从 daily_sales_stat 聚合 UPSERT 到 yearly_sales_stat
     */
    int upsertYearlySalesStat(@Param("statYear") Integer statYear);

    /**
     * 获取队列表中所有未处理的 distinct stat_date
     */
    List<String> fetchDistinctUnprocessedDates();

    /**
     * 获取队列表中所有未处理记录的 id 列表（用于后续标记已处理）
     */
    List<Long> fetchUnprocessedIds();

    /**
     * 将指定 ID 的记录标记为已处理
     */
    int markAsProcessed(@Param("ids") List<Long> ids);

    /**
     * 清理已处理超过指定天数的记录
     */
    int cleanOldProcessed(@Param("days") int days);

    /**
     * 增量刷新：获取队列表中未处理记录的 id + stat_date（每次最多 1000 条）
     */
    List<Map<String, Object>> fetchUnprocessed();
}
