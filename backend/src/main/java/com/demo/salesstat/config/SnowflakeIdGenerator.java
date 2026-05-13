package com.demo.salesstat.config;

/**
 * Twitter Snowflake 算法 ID 生成器
 * 结构：1位符号 + 41位时间戳 + 10位机器ID + 12位序列号
 * 每毫秒最多生成 4096 个 ID，理论 QPS 约 400万/秒
 */
public class SnowflakeIdGenerator {

    private static final long EPOCH          = 1700000000000L; // 2023-11-15 基准时间戳
    private static final long MACHINE_BITS   = 10L;
    private static final long SEQUENCE_BITS  = 12L;

    private static final long MAX_MACHINE_ID = ~(-1L << MACHINE_BITS);   // 1023
    private static final long MAX_SEQUENCE   = ~(-1L << SEQUENCE_BITS);  // 4095

    private static final long MACHINE_SHIFT  = SEQUENCE_BITS;
    private static final long TIMESTAMP_SHIFT = SEQUENCE_BITS + MACHINE_BITS;

    private final long machineId;
    private long sequence   = 0L;
    private long lastMillis = -1L;

    public SnowflakeIdGenerator(long machineId) {
        if (machineId < 0 || machineId > MAX_MACHINE_ID) {
            throw new IllegalArgumentException("machineId 范围 0~" + MAX_MACHINE_ID);
        }
        this.machineId = machineId;
    }

    public synchronized long nextId() {
        long now = System.currentTimeMillis();
        if (now < lastMillis) {
            throw new RuntimeException("时钟回拨，拒绝生成 ID");
        }
        if (now == lastMillis) {
            sequence = (sequence + 1) & MAX_SEQUENCE;
            if (sequence == 0) {
                // 序列号用完，等待下一毫秒
                while ((now = System.currentTimeMillis()) <= lastMillis) {
                    Thread.onSpinWait();
                }
            }
        } else {
            sequence = 0L;
        }
        lastMillis = now;
        return ((now - EPOCH) << TIMESTAMP_SHIFT)
             | (machineId << MACHINE_SHIFT)
             | sequence;
    }
}
