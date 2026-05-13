package com.demo.salesstat.job;

import com.demo.salesstat.mapper.StatJobMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class StatJobService {

    private final StatJobMapper statJobMapper;

    private static final DateTimeFormatter DATE_FMT  = DateTimeFormatter.ofPattern("yyyy-MM-dd");
    private static final DateTimeFormatter MONTH_FMT = DateTimeFormatter.ofPattern("yyyy-MM");
    private static final DateTimeFormatter YEAR_FMT  = DateTimeFormatter.ofPattern("yyyy");

    /**
     * 定时任务：每天凌晨 01:00 统计前一天数据
     */
    @Scheduled(cron = "0 0 1 * * ?")
    public void runDaily() {
        String yesterday = LocalDate.now().minusDays(1).format(DATE_FMT);
        log.info("[StatJob] 开始统计日期: {}", yesterday);
        runForDate(yesterday);
    }

    /**
     * 增量刷新定时任务：每 5 分钟执行一次
     * 消费 stat_refresh_queue，重新统计受影响的日期
     */
    @Scheduled(fixedRate = 300_000)
    public void processRefreshQueue() {
        List<Map<String, Object>> records = statJobMapper.fetchUnprocessed();
        if (records == null || records.isEmpty()) {
            return;
        }

        try {
            // 提取去重的 stat_date 列表
            List<String> dates = records.stream()
                    .map(r -> r.get("stat_date").toString())
                    .distinct()
                    .collect(Collectors.toList());

            log.info("[StatJob] 增量刷新开始, 影响日期: {}", dates);

            // 对每个受影响的日期重新跑统计
            for (String statDate : dates) {
                statJobMapper.upsertDailyStat(statDate);

                String statMonth = LocalDate.parse(statDate, DATE_FMT).format(MONTH_FMT);
                statJobMapper.upsertMonthlyPublisherStat(statMonth);

                int statYear = Integer.parseInt(LocalDate.parse(statDate, DATE_FMT).format(YEAR_FMT));
                statJobMapper.upsertYearlySalesStat(statYear);
            }

            // 标记已处理
            List<Long> ids = records.stream()
                    .map(r -> ((Number) r.get("id")).longValue())
                    .collect(Collectors.toList());
            statJobMapper.markAsProcessed(ids);

            log.info("[StatJob] 增量刷新完成, 处理日期: {}, 队列记录数: {}", dates, ids.size());

        } catch (Exception e) {
            log.error("[StatJob] 增量刷新异常", e);
        }

        // 清理过期已处理记录（保留 7 天）
        statJobMapper.cleanOldProcessed(7);
    }

    /**
     * 手动补跑入口，支持指定任意日期（格式：yyyy-MM-dd）
     */
    public void runForDate(String statDate) {
        try {
            // 1. 日统计
            int dailyRows = statJobMapper.upsertDailyStat(statDate);
            log.info("[StatJob] daily_sales_stat UPSERT 影响行数: {}, statDate: {}", dailyRows, statDate);

            // 2. 月统计（根据日期计算所属月份）
            String statMonth = LocalDate.parse(statDate, DATE_FMT).format(MONTH_FMT);
            int monthlyRows = statJobMapper.upsertMonthlyPublisherStat(statMonth);
            log.info("[StatJob] monthly_publisher_stat UPSERT 影响行数: {}, statMonth: {}", monthlyRows, statMonth);

            // 3. 年度统计（根据日期计算所属年份）
            String statYear = LocalDate.parse(statDate, DATE_FMT).format(YEAR_FMT);
            int yearlyRows = statJobMapper.upsertYearlySalesStat(Integer.parseInt(statYear));
            log.info("[StatJob] yearly_sales_stat UPSERT 影响行数: {}, statYear: {}", yearlyRows, statYear);

        } catch (Exception e) {
            log.error("[StatJob] 统计任务异常, statDate: {}", statDate, e);
            throw e;
        }
    }
}
