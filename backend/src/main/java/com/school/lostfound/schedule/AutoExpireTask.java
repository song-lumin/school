package com.school.lostfound.schedule;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.service.ClaimService;
import com.school.lostfound.service.LostLifecycleService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 自动转超期：公开待认领物品，普通365天、易腐7天 → 状态5（超期待线下处置）
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class AutoExpireTask {

    private static final int PERISHABLE_EXPIRE_DAYS = 7;
    private static final int NORMAL_EXPIRE_DAYS = 365;

    private final FoundItemMapper foundItemMapper;
    private final LostLifecycleService lostLifecycleService;
    private final ClaimService claimService;

    /** 兜底对账：物品下架/归档后，挂在它上面的认领单调成「已拒绝」，别让人一直等 */
    @Scheduled(cron = "0 35 3 * * ?")
    @Transactional
    public void autoReconcileClaimApplies() {
        int closed = claimService.reconcileClosedItemApplies();
        if (closed > 0) {
            log.info("兜底终止认领单 {} 笔（物品已下架/状态变化）", closed);
        }
    }

    /** 待取件超期释放：通过后 30 天没人来拿，物品重新公开，别让一条申请把物品锁死 */
    @Scheduled(cron = "0 50 3 * * ?")
    @Transactional
    public void autoReleaseStalePickups() {
        int released = claimService.releaseStalePickups(30);
        if (released > 0) {
            log.info("超期未取件自动释放 {} 笔", released);
        }
    }

    /** 丢失件收尾巡检：满 3 天催站点、满 30 天无未结工单自动归档、取走后 7 天归档 */
    @Scheduled(cron = "0 40 3 * * ?")
    @Transactional
    public void autoSweepLost() {
        log.info("丢失件生命周期巡检：{}", lostLifecycleService.sweep());
    }

    /**
     * 超期流转：只动公开池（1）。认领中（2）的物品不碰 —— 上面可能挂着还没审完的认领单，
     * 把它转成超期会把那张单子从中间打断（悬挂的申请由 03:35 的对账和 30 天未取件释放兜住）。
     */
    @Scheduled(cron = "0 30 3 * * ?")
    @Transactional
    public void autoExpire() {
        LocalDateTime now = LocalDateTime.now();

        List<FoundItem> items = foundItemMapper.selectList(
                new LambdaQueryWrapper<FoundItem>()
                        .eq(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode()));

        int count = 0;
        for (FoundItem item : items) {
            int expireDays = item.getPerishable() == 1
                    ? PERISHABLE_EXPIRE_DAYS : NORMAL_EXPIRE_DAYS;
            if (item.getPublishedAt().plusDays(expireDays).isBefore(now)) {
                item.setItemStatus(ItemStatus.EXPIRED.getCode());
                foundItemMapper.updateById(item);
                count++;
            }
        }

        if (count > 0) {
            log.info("自动转超期完成，共处理 {} 条物品（易腐{}天、普通{}天）",
                    count, PERISHABLE_EXPIRE_DAYS, NORMAL_EXPIRE_DAYS);
        }
    }
}
