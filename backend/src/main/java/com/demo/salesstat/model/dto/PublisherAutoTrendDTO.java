package com.demo.salesstat.model.dto;

import lombok.Data;

/**
 * 自动趋势查询 DTO
 * 自动返回 Top N 发布人的月度趋势
 */
@Data
public class PublisherAutoTrendDTO {

    /** 默认返回 Top 10 发布人 */
    private Integer limit = 10;

    /** 起始月份，格式 yyyy-MM */
    private String startMonth;

    /** 结束月份，格式 yyyy-MM */
    private String endMonth;
}
