package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.User;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.MessageService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 「待归还」（item_status=7）的时限兜底。
 *
 * 此前这一状态没有任何巡检：误领人不送回、点位忘了点「归还入库」，这件就永久卡住，
 * 真失主永远等不到。这里补两条线：
 *   1) 满 14 天给点位负责人发一次催办（只发一次，靠 returning_remind_at 去重）；
 *   2) 满 30 天自动转作废（0），写明原因并通知发布人 / 误领人 / 点位，三方都留痕。
 *
 * 口径与丢失一致：判不了事实就不罚人 —— 作废只关单，不扣任何人的诚信分。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ReturningLifecycleService {

    /** 满这么多天催点位一次 */
    private static final int REMIND_DAYS = 14;
    /** 满这么多天自动作废归档 */
    private static final int VOID_DAYS = 30;

    private final FoundItemMapper foundItemMapper;
    private final ClaimApplyMapper claimApplyMapper;
    private final DropPointMapper dropPointMapper;
    private final UserMapper userMapper;
    private final MessageService messageService;

    @Transactional
    public Map<String, Object> sweep() {
        LocalDateTime now = LocalDateTime.now();
        List<FoundItem> list = foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.RETURNING.getCode()));

        int reminded = 0;
        int voided = 0;
        for (FoundItem item : list) {
            LocalDateTime base = item.getReturningAt() != null ? item.getReturningAt() : item.getUpdatedAt();
            if (base == null) {
                continue;
            }
            long days = Duration.between(base, now).toDays();
            if (days >= VOID_DAYS) {
                voidReturning(item, days);
                voided++;
            } else if (days >= REMIND_DAYS && item.getReturningRemindAt() == null) {
                remindPoint(item, days);
                reminded++;
            }
        }
        if (!list.isEmpty()) {
            log.info("待归还巡检：扫描 {} 件，催办 {} 件，自动作废 {} 件", list.size(), reminded, voided);
        }

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("scanned", list.size());
        result.put("reminded", reminded);
        result.put("voided", voided);
        return result;
    }

    /** 满 14 天：只打扰点位一次，说清「再不收回 30 天就作废」 */
    private void remindPoint(FoundItem item, long days) {
        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        ClaimApply last = lastCompletedApply(item.getId());
        String claimerLine = last == null ? "认领人" : displayName(userMapper.selectById(last.getClaimerId()));

        String content = String.format(
                "物品《%s》（#%d）已挂在「待归还」%d 天，实物应由误领人%s送回站点。"
                        + "请核对是否已收回：已收回就点「归还入库」，物品会重新公开、拾获奖励重新结算；"
                        + "仍未送回则电话联系催一次。满 %d 天系统将自动作废并通知双方，无需你操作。",
                item.getTitle(), item.getId(), days, claimerLine, VOID_DAYS);

        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(),
                    "催办 · 待归还满 " + days + " 天（物品#" + item.getId() + "）",
                    content, "RETURN_REMIND", item.getId(), last == null ? null : last.getId());
        } else {
            // 站点没配负责人：直接报系统管理员，别让提醒消失在空气里
            for (User admin : sysAdmins()) {
                messageService.push(admin.getId(),
                        "催办 · 待归还满 " + days + " 天且站点未配负责人（物品#" + item.getId() + "）",
                        content, "RETURN_REMIND", item.getId(), last == null ? null : last.getId());
            }
        }

        item.setReturningRemindAt(LocalDateTime.now());
        foundItemMapper.updateById(item);
        log.info("待归还催办已发：itemId={}, 已挂 {} 天", item.getId(), days);
    }

    /** 满 30 天：作废关单 + 三方通知，一分不扣 */
    private void voidReturning(FoundItem item, long days) {
        ClaimApply last = lastCompletedApply(item.getId());
        LocalDateTime now = LocalDateTime.now();

        item.setItemStatus(ItemStatus.VOIDED.getCode());
        item.setTakedownReason("误领件满 " + VOID_DAYS + " 天未送回站点，系统自动作废");
        item.setTakedownAt(now);
        foundItemMapper.updateById(item);

        String reason = String.format(
                "物品《%s》（#%d）自 %s 起处于「待归还」，已满 %d 天仍未送回站点，系统按 %d 天规则自动作废。"
                        + "本次作废不扣任何人诚信分；若实物后来找到，可重新发布为新物品。",
                item.getTitle(), item.getId(),
                item.getReturningAt() == null ? "-" : item.getReturningAt().toLocalDate(), days, VOID_DAYS);

        // 发布人（拾获者）
        if (item.getFounderId() != null) {
            messageService.push(item.getFounderId(),
                    "物品已自动作废 · " + item.getTitle(),
                    reason + "你的投放 +1 分保留；本次拾获奖励因未能完成交付，仍为回滚状态。",
                    "RETURN_VOID", item.getId(), last == null ? null : last.getId());
        }
        // 误领人
        if (last != null && last.getClaimerId() != null) {
            messageService.push(last.getClaimerId(),
                    "误领件已自动作废 · " + item.getTitle(),
                    reason + "你已计 1 次误领，本次不再额外扣分；如手上仍有该物品，请直接交到原投放点。",
                    "RETURN_VOID", item.getId(), last.getId());
        }
        // 点位
        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(),
                    "待归还已自动作废 · " + item.getTitle(),
                    reason + "该物品已从待办中移除，无需再点收回；如实物到站，请按新物品重新入库。",
                    "RETURN_VOID", item.getId(), last == null ? null : last.getId());
        }

        log.info("待归还自动作废：itemId={}, 已挂 {} 天", item.getId(), days);
    }

    private ClaimApply lastCompletedApply(Long itemId) {
        return claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                        .eq(ClaimApply::getItemId, itemId)
                        .eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode())
                        .orderByDesc(ClaimApply::getPickupTime)
                        .last("LIMIT 1"))
                .stream().findFirst().orElse(null);
    }

    private List<User> sysAdmins() {
        return userMapper.selectList(new LambdaQueryWrapper<User>()
                .eq(User::getRole, "SYS_ADMIN")
                .eq(User::getStatus, 1));
    }

    private String displayName(User user) {
        if (user == null) {
            return "认领人";
        }
        return user.getRealName() == null || user.getRealName().isBlank()
                ? user.getUsername() : user.getRealName();
    }
}