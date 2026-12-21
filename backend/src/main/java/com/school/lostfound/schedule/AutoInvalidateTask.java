package com.school.lostfound.schedule;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.HandInLog;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.HandInLogMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * 待入库超时作废（只负责「还没公开的东西」，超期流转归 {@link AutoExpireTask}）。
 * <ol>
 *   <li><b>根本没送到点位</b>（待投放 6，且没有「已送到待入库」记录）→ 满 7 天作废，hand_in_log 置 3。</li>
 *   <li><b>已送到、但点位忘了核对</b>（待投放 6，hand_in_log 是「已送到待入库」）→ 满 30 天作废。
 *       这一档以前和上面共用 7 天，等于「学生把东西交到站点了、站点忘了点，一周后实物还在抽屉里，
 *       账上已经判作废」。实物在站点，所以给到 30 天，和待归还件的兜底口径一致。</li>
 * </ol>
 * 以前这里还顺手把「公开/认领中满 365 天（易腐 7 天）」也转成超期，和 AutoExpireTask 重复，
 * 而且会把正在审核的认领单（item=2）一起打断 —— 已移除，超期统一由 AutoExpireTask 在 03:30 处理。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class AutoInvalidateTask {

    /** 发布后一直没送到点位：7 天作废（东西根本不在站点，没有保管价值） */
    private static final int PENDING_DELIVERY_TIMEOUT_DAYS = 7;
    /** 已送到点位、点位没核对：30 天作废（实物在站点，必须给足处理窗口） */
    private static final int PENDING_CHECKIN_TIMEOUT_DAYS = 30;
    private static final int HAND_IN_DELIVERED = 1;

    private final FoundItemMapper foundItemMapper;
    private final HandInLogMapper handInLogMapper;

    @Scheduled(cron = "0 30 2 * * ?")
    @Transactional
    public void autoInvalidate() {
        LocalDateTime now = LocalDateTime.now();

        List<FoundItem> pendingItems = foundItemMapper.selectList(
                new LambdaQueryWrapper<FoundItem>()
                        .eq(FoundItem::getItemStatus, ItemStatus.PENDING_PLACEMENT.getCode()));
        if (pendingItems.isEmpty()) {
            return;
        }

        List<Long> pendingIds = pendingItems.stream().map(FoundItem::getId).toList();
        Map<Long, HandInLog> logByItem = handInLogMapper.selectList(
                        new LambdaQueryWrapper<HandInLog>().in(HandInLog::getItemId, pendingIds))
                .stream()
                .collect(Collectors.toMap(HandInLog::getItemId, Function.identity(), (a, b) -> a));

        List<FoundItem> deliveryTimeout = new ArrayList<>();
        List<FoundItem> checkinTimeout = new ArrayList<>();
        for (FoundItem item : pendingItems) {
            HandInLog logRecord = logByItem.get(item.getId());
            boolean delivered = logRecord != null
                    && logRecord.getHandInStatus() != null
                    && logRecord.getHandInStatus() == HAND_IN_DELIVERED;
            LocalDateTime start = (logRecord != null && logRecord.getHandedInAt() != null)
                    ? logRecord.getHandedInAt() : item.getPublishedAt();
            if (start == null) {
                continue;
            }
            if (delivered) {
                if (start.plusDays(PENDING_CHECKIN_TIMEOUT_DAYS).isBefore(now)) {
                    checkinTimeout.add(item);
                }
            } else if (start.plusDays(PENDING_DELIVERY_TIMEOUT_DAYS).isBefore(now)) {
                deliveryTimeout.add(item);
            }
        }

        List<FoundItem> toVoid = new ArrayList<>(deliveryTimeout);
        toVoid.addAll(checkinTimeout);
        for (FoundItem item : toVoid) {
            item.setItemStatus(ItemStatus.VOIDED.getCode());
            foundItemMapper.updateById(item);
            HandInLog logRecord = logByItem.get(item.getId());
            if (logRecord != null) {
                logRecord.setHandInStatus(3);
                handInLogMapper.updateById(logRecord);
            }
        }

        if (!deliveryTimeout.isEmpty()) {
            log.info("未送到点位自动作废完成（7 天），共 {} 条", deliveryTimeout.size());
        }
        if (!checkinTimeout.isEmpty()) {
            log.info("已送到未核对自动作废完成（30 天），共 {} 条", checkinTimeout.size());
        }
    }
}