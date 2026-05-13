package com.demo.salesstat.service;

import com.demo.salesstat.mapper.SalesStatMapper;
import com.demo.salesstat.model.dto.StatQueryDTO;
import com.demo.salesstat.model.vo.BrandStatVO;
import com.demo.salesstat.model.vo.KpiVO;
import com.demo.salesstat.model.vo.Top100VO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class SalesStatService {

    private final SalesStatMapper salesStatMapper;

    public KpiVO queryKpi(StatQueryDTO q) {
        if ("year".equals(q.getQueryType())) {
            return salesStatMapper.queryKpiYearly(q.getStatValue());
        }
        return salesStatMapper.queryKpi(q.getStartDate(), q.getEndDate());
    }

    public List<Top100VO> queryTop100(StatQueryDTO q) {
        if ("year".equals(q.getQueryType())) {
            return salesStatMapper.queryTop100Yearly(q.getStatValue());
        }
        return salesStatMapper.queryTop100(q.getStartDate(), q.getEndDate());
    }

    public List<BrandStatVO> queryBrandStat(StatQueryDTO q) {
        if ("year".equals(q.getQueryType())) {
            return salesStatMapper.queryBrandStatYearly(q.getStatValue());
        }
        return salesStatMapper.queryBrandStat(q.getStartDate(), q.getEndDate());
    }
}
