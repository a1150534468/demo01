package com.demo.salesstat.model.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class Top100VO {
    private Integer rank;
    private Long baseId;
    private String brand;
    private String model;
    private String description;
    private Integer monthlyOrderCount;
    private BigDecimal monthlyTotalAmount;
}
