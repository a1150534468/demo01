package com.demo.salesstat.controller;

import com.demo.salesstat.model.Result;
import com.demo.salesstat.model.dto.PublisherAutoTrendDTO;
import com.demo.salesstat.model.dto.PublisherTrendDTO;
import com.demo.salesstat.model.vo.PublisherSimpleVO;
import com.demo.salesstat.model.vo.PublisherTrendVO;
import com.demo.salesstat.service.PublisherService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class PublisherController {

    private final PublisherService publisherService;

    /**
     * 发布人搜索（模糊匹配姓名）
     * GET /api/publisher/search?keyword=张
     */
    @GetMapping("/publisher/search")
    public Result<List<PublisherSimpleVO>> search(@RequestParam String keyword) {
        return Result.ok(publisherService.search(keyword));
    }

    /**
     * 发布人月度销售金额趋势
     * POST /api/stat/publisher/trend
     * Body: { "publisherIds": [1,2,3], "startMonth": "2024-01", "endMonth": "2024-12" }
     */
    @PostMapping("/stat/publisher/trend")
    public Result<PublisherTrendVO> trend(@RequestBody PublisherTrendDTO dto) {
        if (dto.getPublisherIds() == null || dto.getPublisherIds().isEmpty()) {
            return Result.fail("publisherIds 不能为空");
        }
        if (dto.getPublisherIds().size() > 5) {
            return Result.fail("最多同时对比 5 个发布人");
        }
        return Result.ok(publisherService.queryTrend(dto));
    }

    /**
     * 自动查询 Top N 发布人月度销售金额趋势
     * POST /api/stat/publisher/auto-trend
     * Body: { "limit": 10, "startMonth": "2024-01", "endMonth": "2024-12" }
     */
    @PostMapping("/stat/publisher/auto-trend")
    public Result<PublisherTrendVO> autoTrend(@RequestBody PublisherAutoTrendDTO dto) {
        return Result.ok(publisherService.queryAutoTrend(dto));
    }
}
