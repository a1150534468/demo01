package com.demo.salesstat;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
@MapperScan("com.demo.salesstat.mapper")
public class SalesStatApplication {
    public static void main(String[] args) {
        SpringApplication.run(SalesStatApplication.class, args);
    }
}
