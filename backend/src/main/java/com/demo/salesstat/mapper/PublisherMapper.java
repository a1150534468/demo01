package com.demo.salesstat.mapper;

import com.demo.salesstat.model.entity.MonthlyStatRow;
import com.demo.salesstat.model.vo.PublisherSimpleVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface PublisherMapper {

    /**
     * 模糊搜索发布人，最多返回 20 条
     */
    List<PublisherSimpleVO> searchByName(@Param("keyword") String keyword);

    /**
     * 查询指定发布人在指定月份范围内的月度销售数据
     */
    List<MonthlyStatRow> queryMonthlyTrend(@Param("publisherIds") List<Long> publisherIds,
                                           @Param("startMonth") String startMonth,
                                           @Param("endMonth") String endMonth);

    /**
     * 查询 Top N 发布人在指定月份范围内的月度销售数据
     * 按指定月份范围内的总销售额排序
     */
    List<MonthlyStatRow> queryTopPublishersTrend(@Param("startMonth") String startMonth,
                                                  @Param("endMonth") String endMonth,
                                                  @Param("limit") int limit);
}
