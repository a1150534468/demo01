package com.demo.salesstat.service;

import com.demo.salesstat.mapper.PublisherMapper;
import com.demo.salesstat.model.dto.PublisherAutoTrendDTO;
import com.demo.salesstat.model.dto.PublisherTrendDTO;
import com.demo.salesstat.model.entity.MonthlyStatRow;
import com.demo.salesstat.model.vo.PublisherSimpleVO;
import com.demo.salesstat.model.vo.PublisherTrendVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.YearMonth;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class PublisherService {

    private final PublisherMapper publisherMapper;

    private static final DateTimeFormatter MONTH_FMT = DateTimeFormatter.ofPattern("yyyy-MM");

    public List<PublisherSimpleVO> search(String keyword) {
        return publisherMapper.searchByName(keyword);
    }

    public PublisherTrendVO queryTrend(PublisherTrendDTO dto) {
        List<MonthlyStatRow> rows = publisherMapper.queryMonthlyTrend(
                dto.getPublisherIds(), dto.getStartMonth(), dto.getEndMonth());

        // 构建完整月份列表
        List<String> months = buildMonthList(dto.getStartMonth(), dto.getEndMonth());

        // 按 publisherId 分组，建立 月份 -> 金额 映射
        Map<Long, Map<String, BigDecimal>> dataMap = new LinkedHashMap<>();
        Map<Long, String> nameMap = new LinkedHashMap<>();
        for (MonthlyStatRow row : rows) {
            dataMap.computeIfAbsent(row.getPublisherId(), k -> new HashMap<>())
                   .put(row.getStatMonth(), row.getTotalAmount());
            nameMap.put(row.getPublisherId(), row.getRealName());
        }

        // 保证入参中的所有 publisherId 都有 series，即使无数据也补零
        for (Long pid : dto.getPublisherIds()) {
            dataMap.putIfAbsent(pid, new HashMap<>());
        }

        // 组装 series，无数据的月份补 0
        List<PublisherTrendVO.SeriesItem> series = new ArrayList<>();
        for (Long pid : dto.getPublisherIds()) {
            Map<String, BigDecimal> monthData = dataMap.getOrDefault(pid, Collections.emptyMap());
            List<BigDecimal> values = new ArrayList<>();
            for (String month : months) {
                values.add(monthData.getOrDefault(month, BigDecimal.ZERO));
            }
            PublisherTrendVO.SeriesItem item = new PublisherTrendVO.SeriesItem();
            item.setPublisherId(pid);
            item.setName(nameMap.getOrDefault(pid, "未知"));
            item.setData(values);
            series.add(item);
        }

        PublisherTrendVO vo = new PublisherTrendVO();
        vo.setMonths(months);
        vo.setSeries(series);
        return vo;
    }

    /**
     * 自动查询 Top N 发布人的月度趋势
     */
    public PublisherTrendVO queryAutoTrend(PublisherAutoTrendDTO dto) {
        int limit = dto.getLimit() != null ? dto.getLimit() : 10;
        List<MonthlyStatRow> rows = publisherMapper.queryTopPublishersTrend(
                dto.getStartMonth(), dto.getEndMonth(), limit);

        // 构建完整月份列表
        List<String> months = buildMonthList(dto.getStartMonth(), dto.getEndMonth());

        // 按 publisherId 分组
        Map<Long, List<MonthlyStatRow>> grouped = rows.stream()
                .collect(Collectors.groupingBy(MonthlyStatRow::getPublisherId, LinkedHashMap::new, Collectors.toList()));

        // 计算每个发布人的总销售额，按总销售额降序排序取 Top N
        List<Map.Entry<Long, BigDecimal>> topPublishers = grouped.entrySet().stream()
                .map(e -> Map.entry(e.getKey(), e.getValue().stream()
                        .map(MonthlyStatRow::getTotalAmount)
                        .reduce(BigDecimal.ZERO, BigDecimal::add)))
                .sorted(Map.Entry.<Long, BigDecimal>comparingByValue().reversed())
                .limit(limit)
                .collect(Collectors.toList());

        // 组装 series
        List<PublisherTrendVO.SeriesItem> series = new ArrayList<>();
        for (Map.Entry<Long, BigDecimal> entry : topPublishers) {
            Long pid = entry.getKey();
            List<MonthlyStatRow> publisherRows = grouped.get(pid);

            // 建立月份 -> 金额映射
            Map<String, BigDecimal> monthData = publisherRows.stream()
                    .collect(Collectors.toMap(MonthlyStatRow::getStatMonth, MonthlyStatRow::getTotalAmount, (a, b) -> a));

            // 填充数据
            List<BigDecimal> values = new ArrayList<>();
            for (String month : months) {
                values.add(monthData.getOrDefault(month, BigDecimal.ZERO));
            }

            PublisherTrendVO.SeriesItem item = new PublisherTrendVO.SeriesItem();
            item.setPublisherId(pid);
            item.setName(publisherRows.get(0).getRealName());
            item.setData(values);
            series.add(item);
        }

        PublisherTrendVO vo = new PublisherTrendVO();
        vo.setMonths(months);
        vo.setSeries(series);
        return vo;
    }

    /** 生成 startMonth ~ endMonth 之间的所有月份字符串列表 */
    private List<String> buildMonthList(String startMonth, String endMonth) {
        List<String> months = new ArrayList<>();
        YearMonth cur = YearMonth.parse(startMonth, MONTH_FMT);
        YearMonth end = YearMonth.parse(endMonth, MONTH_FMT);
        while (!cur.isAfter(end)) {
            months.add(cur.format(MONTH_FMT));
            cur = cur.plusMonths(1);
        }
        return months;
    }
}
