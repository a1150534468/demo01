package com.demo.salesstat.model.dto;

import lombok.Data;

import java.util.List;

@Data
public class PublisherTrendDTO {
    /** 发布人 ID 列表，最多 5 个 */
    private List<Long> publisherIds;
    /** 起始月份，格式：yyyy-MM */
    private String startMonth;
    /** 结束月份，格式：yyyy-MM */
    private String endMonth;
}
