package com.demo.salesstat.model.entity;

import lombok.Data;
import java.math.BigDecimal;

/** 从 monthly_publisher_stat JOIN user 查出的中间结果 */
@Data
public class MonthlyStatRow {
    private Long publisherId;
    private String realName;
    private String statMonth;
    private BigDecimal totalAmount;
}
