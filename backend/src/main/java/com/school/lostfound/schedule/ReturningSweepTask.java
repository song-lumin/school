package com.school.lostfound.schedule;

import com.school.lostfound.service.impl.ReturningLifecycleService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * 「待归还」时限兜底：每天 03:55 扫一次。
 * 满 14 天催点位一次，满 30 天自动作废并通知三方 —— 这条状态此前完全没有兜底，
 * 误领人不送回就永久卡住，真失主永远等不到。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ReturningSweepTask {

    private final ReturningLifecycleService returningLifecycleService;

    @Scheduled(cron = "0 55 3 * * ?")
    public void sweepReturningItems() {
        try {
            returningLifecycleService.sweep();
        } catch (Exception e) {
            log.error("待归还巡检失败", e);
        }
    }
}