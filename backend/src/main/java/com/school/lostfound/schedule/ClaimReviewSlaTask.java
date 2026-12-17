package com.school.lostfound.schedule;

import com.school.lostfound.service.ClaimService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * 认领审核时限（SLA）催办：每小时扫一次，待审申请满 24 小时没处理就催。
 * 第一次催点位负责人，第 2、3 次升级给系统管理员，单笔最多 3 次。
 *
 * 为什么需要它：点位是认领审核的唯一决策者，但「谁都可以不审」这件事之前没有任何代价——
 * 申请会一直挂在待审，物品也一直停在公开，用户只能干等。这个任务把「拖着」变成有人被提醒。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ClaimReviewSlaTask {

    private final ClaimService claimService;

    @Scheduled(cron = "0 5 * * * ?")
    public void escalatePendingReviews() {
        try {
            claimService.escalatePendingReviews();
        } catch (Exception e) {
            // 定时任务不能把异常抛出去影响下一次调度
            log.error("认领审核 SLA 催办失败", e);
        }
    }
}