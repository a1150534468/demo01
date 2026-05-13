package com.demo.salesstat.controller;

import com.demo.salesstat.job.StatJobService;
import com.demo.salesstat.model.Result;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/job")
@RequiredArgsConstructor
public class StatJobController {

    private final StatJobService statJobService;

    /**
     * 手动触发补跑，传入指定日期
     * 示例：POST /api/job/run?statDate=2024-01-15
     */
    @PostMapping("/run")
    public Result<String> run(@RequestParam String statDate) {
        statJobService.runForDate(statDate);
        return Result.ok("统计完成: " + statDate);
    }
}
