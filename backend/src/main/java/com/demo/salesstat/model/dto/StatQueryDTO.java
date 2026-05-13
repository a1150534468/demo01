package com.demo.salesstat.model.dto;

import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.time.YearMonth;
import java.time.format.DateTimeFormatter;

/**
 * 统计查询入参 DTO
 * 支持三种查询模式（由 queryType 决定）：
 *   yearMonth : 年月查（默认），format=2024-01
 *   year      : 年查，format=2024
 *   day       : 日查，format=2024-01-15
 */
@Data
public class StatQueryDTO {

    /** 查询类型：yearMonth（默认）| year | day */
    private String queryType = "yearMonth";

    /**
     * 年月查时：statValue = "2024-01"
     * 年查时：    statValue = "2024"
     * 日查时：    statValue = "2024-01-15"
     */
    @NotNull(message = "statValue 不能为空")
    private String statValue;

    private static final DateTimeFormatter DATE_FMT  = DateTimeFormatter.ofPattern("yyyy-MM-dd");
    private static final DateTimeFormatter MONTH_FMT = DateTimeFormatter.ofPattern("yyyy-MM");

    /** 解析为查询范围起点（startDate <= statDate <= endDate） */
    public String getStartDate() {
        return switch (queryType) {
            case "year"      -> statValue + "-01-01";
            case "day"       -> statValue;
            default          -> {  // yearMonth
                YearMonth ym = YearMonth.parse(statValue, MONTH_FMT);
                yield ym.atDay(1).format(DATE_FMT);
            }
        };
    }

    /** 解析为查询范围终点 */
    public String getEndDate() {
        return switch (queryType) {
            case "year"      -> statValue + "-12-31";
            case "day"       -> statValue;
            default          -> {  // yearMonth
                YearMonth ym = YearMonth.parse(statValue, MONTH_FMT);
                yield ym.atEndOfMonth().format(DATE_FMT);
            }
        };
    }

    /** 统计周期名称（用于返回给前端展示） */
    public String getPeriodLabel() {
        return switch (queryType) {
            case "year"   -> statValue + "年";
            case "day"    -> statValue;
            default       -> statValue;  // yearMonth
        };
    }
}
