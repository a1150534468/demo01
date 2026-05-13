package com.demo.salesstat.model.vo;

import lombok.Data;
import java.math.BigDecimal;

@Data
public class KpiVO {
    private Long totalOrders;
    private BigDecimal totalAmount;
    private Long top100Orders;
    private BigDecimal top100Amount;
}
