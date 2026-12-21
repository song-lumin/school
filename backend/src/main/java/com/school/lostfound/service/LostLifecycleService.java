package com.school.lostfound.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.Dispute;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.DisputeMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 丢失件收尾巡检：解决「判丢之后没有终点」。
 * 规则（按优先级）：已取走满 7 天 → 归档；找回后 30 天未取走 → 归档；
 * 判丢满 30 天且无未结工单 → 归档；判丢满 3 天 → 催一次站点。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class LostLifecycleService {

    /** 判丢满 3 天提醒站点收尾 */
    public static final int REMIND_AFTER_DAYS = 3;
    /** 判丢 / 找回后满 30 天自动归档 */
    public static final int ARCHIVE_AFTER_DAYS = 30;
    /** 失主取走后满 7 天归档 */
    public static final int ARCHIVE_AFTER_TAKEN_DAYS = 7;

    private final FoundItemMapper foundItemMapper;
    private final DisputeMapper disputeMapper;
    private final ClaimApplyMapper claimApplyMapper;
    private final DropPointMapper dropPointMapper;
    private final MessageService messageService;
    private final LostRecordService lostRecordService;

    @Transactional
    public Map<String, Object> sweep() {
        LocalDateTime now = LocalDateTime.now();
        List<FoundItem> items = foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.LOST.getCode())
                .isNotNull(FoundItem::getLostAt));

        int reminded = 0;
        int archived = 0;
        int keptByDispute = 0;

        for (FoundItem item : items) {
            // ① 已取走：满 7 天收尾归档
            if (item.getTakenAt() != null) {
                if (!item.getTakenAt().plusDays(ARCHIVE_AFTER_TAKEN_DAYS).isAfter(now)) {
                    archive(item, now, "失主已取走满 " + ARCHIVE_AFTER_TAKEN_DAYS + " 天，系统自动归档", "已取走");
                    archived++;
                }
                continue;
            }
            // ② 已找回但没人来取：满 30 天归档
            if (item.getLostRecoveredAt() != null) {
                if (!item.getLostRecoveredAt().plusDays(ARCHIVE_AFTER_DAYS).isAfter(now)) {
                    archive(item, now, "找回后 " + ARCHIVE_AFTER_DAYS + " 天仍未取走，系统自动归档", "已找回未取走");
                    archived++;
                }
                continue;
            }
            // ③ 一直没找回来：满 30 天且没有未结工单才归档，有工单在查就等结论
            if (!item.getLostAt().plusDays(ARCHIVE_AFTER_DAYS).isAfter(now)) {
                long open = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                        .eq(Dispute::getItemId, item.getId())
                        .in(Dispute::getStatus, 0, 3));
                if (open > 0) {
                    keptByDispute++;
                    continue;
                }
                archive(item, now, "判为丢失满 " + ARCHIVE_AFTER_DAYS + " 天且无未结工单，系统自动归档", "判丢超期");
                archived++;
                continue;
            }
            // ④ 满 3 天：催站点一次，不重复打扰
            boolean overThreeDays = !item.getLostAt().plusDays(REMIND_AFTER_DAYS).isAfter(now);
            if (overThreeDays && item.getLostRemindAt() == null) {
                DropPoint point = item.getDropPointId() == null
                        ? null : dropPointMapper.selectById(item.getDropPointId());
                if (point != null && point.getAdminId() != null) {
                    messageService.push(point.getAdminId(),
                            "丢失件已挂 " + REMIND_AFTER_DAYS + " 天 · 请核实收尾",
                            "「" + item.getTitle() + "」判为丢失已满 " + REMIND_AFTER_DAYS + " 天还没收尾。"
                                    + "请尽快确认：找到了点「找回」，确实找不到点「管理员下架」。"
                                    + "满 " + ARCHIVE_AFTER_DAYS + " 天且无未结工单，系统会自动归档。",
                            "LOST_REMIND", item.getId(), null);
                }
                foundItemMapper.update(null, new LambdaUpdateWrapper<FoundItem>()
                        .eq(FoundItem::getId, item.getId())
                        .set(FoundItem::getLostRemindAt, now));
                reminded++;
            }
        }

        Map<String, Object> r = new LinkedHashMap<>();
        r.put("scanned", items.size());
        r.put("reminded", reminded);
        r.put("archived", archived);
        r.put("keptByOpenDispute", keptByDispute);
        log.info("丢失件巡检完成：{}", r);
        return r;
    }

    /** 归档收尾：写状态与原因，通知发布人、站点负责人、以及每一位因丢失被终止的申请人 */
    private void archive(FoundItem item, LocalDateTime now, String reason, String stage) {
        foundItemMapper.update(null, new LambdaUpdateWrapper<FoundItem>()
                .eq(FoundItem::getId, item.getId())
                .set(FoundItem::getItemStatus, ItemStatus.ARCHIVED.getCode())
                .set(FoundItem::getTakedownReason, reason)
                .set(FoundItem::getTakedownAt, now)
                .set(FoundItem::getAutoArchivedAt, now));

        Long publisherId = item.getActualFounderId() != null
                ? item.getActualFounderId() : item.getFounderId();
        if (publisherId != null) {
            messageService.push(publisherId, "丢失件已归档 · 不扣诚信分",
                    "「" + item.getTitle() + "」" + reason + "。物品不再挂在丢失清单；此事非你责任，诚信分不受影响。",
                    "RETURN", item.getId(), null);
        }
        DropPoint point = item.getDropPointId() == null
                ? null : dropPointMapper.selectById(item.getDropPointId());
        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(), "丢失件已自动归档",
                    "「" + item.getTitle() + "」（" + stage + "）" + reason + "。可在丢失清单的「全部」里查看。",
                    "RETURN", item.getId(), null);
        }
        List<ClaimApply> terminated = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失"));
        for (ClaimApply a : terminated) {
            if (a.getClaimerId() == null) {
                continue;
            }
            messageService.push(a.getClaimerId(), "丢失件已归档 · 你的申请已终止",
                    "「" + item.getTitle() + "」" + reason + "。不再重开线上认领；如后续有人送回，站点会另行通知。",
                    "RETURN", item.getId(), a.getId());
        }
        log.info("丢失件自动归档：itemId={}, stage={}, reason={}", item.getId(), stage, reason);
        lostRecordService.onClosed(item.getId(), null,
                item.getTakenAt() != null ? "TAKEN" : "ARCHIVED", reason);
    }
}
