package com.demo.salesstat.model.vo;

import lombok.Data;
import java.math.BigDecimal;

@Data
public class BrandStatVO {
    private String brand;
    private Long orderCount;
    private BigDecimal totalAmount;
}
