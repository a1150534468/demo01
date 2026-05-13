package com.demo.salesstat.mapper;

import com.demo.salesstat.model.vo.BrandStatVO;
import com.demo.salesstat.model.vo.KpiVO;
import com.demo.salesstat.model.vo.Top100VO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface SalesStatMapper {

    List<Top100VO> queryTop100(@Param("startDate") String startDate,
                               @Param("endDate") String endDate);

    List<Top100VO> queryTop100Yearly(@Param("statYear") String statYear);

    KpiVO queryKpi(@Param("startDate") String startDate,
                   @Param("endDate") String endDate);

    KpiVO queryKpiYearly(@Param("statYear") String statYear);

    List<BrandStatVO> queryBrandStat(@Param("startDate") String startDate,
                                     @Param("endDate") String endDate);

    List<BrandStatVO> queryBrandStatYearly(@Param("statYear") String statYear);
}
