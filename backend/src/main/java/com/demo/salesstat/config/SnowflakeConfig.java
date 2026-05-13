package com.demo.salesstat.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class SnowflakeConfig {

    /**
     * machineId 可通过配置文件注入，多实例部署时每个节点设置不同值（0~1023）
     * 单机默认 1
     */
    @Bean
    public SnowflakeIdGenerator snowflakeIdGenerator() {
        return new SnowflakeIdGenerator(1L);
    }
}
