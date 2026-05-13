package com.demo.salesstat.model.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

@Data
public class PublisherTrendVO {
    /** 月份列表，如 ["2024-01","2024-02",...] */
    private List<String> months;
    /** 每个发布人的趋势数据 */
    private List<SeriesItem> series;

    @Data
    public static class SeriesItem {
        private Long publisherId;
        private String name;
        /** 与 months 一一对应，某月无数据则为 0 */
        private List<BigDecimal> data;
    }
}
