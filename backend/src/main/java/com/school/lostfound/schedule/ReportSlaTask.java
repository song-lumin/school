package com.school.lostfound.schedule;

import com.school.lostfound.service.ReportService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * 举报处置时限（SLA）催办：每小时扫一次，待处理满 24 小时就催系统管理员，单条最多 3 次。
 * 举报是「别人在指认一件事有问题」，压着不判比判错更伤信任。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ReportSlaTask {

    private final ReportService reportService;

    @Scheduled(cron = "0 10 * * * ?")
    public void escalateUnhandledReports() {
        try {
            reportService.escalateUnhandledReports();
        } catch (Exception e) {
            log.error("举报处置 SLA 催办失败", e);
        }
    }
}