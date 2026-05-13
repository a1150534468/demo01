package com.demo.salesstat.controller;

import com.demo.salesstat.model.Result;
import com.demo.salesstat.model.dto.StatQueryDTO;
import com.demo.salesstat.model.vo.BrandStatVO;
import com.demo.salesstat.model.vo.KpiVO;
import com.demo.salesstat.model.vo.Top100VO;
import com.demo.salesstat.service.SalesStatService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/stat")
@RequiredArgsConstructor
public class SalesStatController {

    private final SalesStatService salesStatService;

    /**
     * KPI 总览
     * POST /api/stat/kpi
     * Body: { "queryType": "yearMonth", "statValue": "2024-01" }
     *       { "queryType": "year",      "statValue": "2024" }
     *       { "queryType": "day",       "statValue": "2024-01-15" }
     */
    @PostMapping("/kpi")
    public Result<KpiVO> kpi(@Valid @RequestBody StatQueryDTO q) {
        return Result.ok(salesStatService.queryKpi(q));
    }

    /**
     * 月度 / 年度 / 单日 销售量 Top100
     */
    @PostMapping("/top100")
    public Result<List<Top100VO>> top100(@Valid @RequestBody StatQueryDTO q) {
        List<Top100VO> list = salesStatService.queryTop100(q);
        for (int i = 0; i < list.size(); i++) {
            list.get(i).setRank(i + 1);
        }
        return Result.ok(list);
    }

    /**
     * 品牌统计
     */
    @PostMapping("/brand")
    public Result<List<BrandStatVO>> brand(@Valid @RequestBody StatQueryDTO q) {
        return Result.ok(salesStatService.queryBrandStat(q));
    }
}
