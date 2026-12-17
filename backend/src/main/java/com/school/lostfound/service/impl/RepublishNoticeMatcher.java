package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.LostNotice;
import com.school.lostfound.entity.SysMessage;
import com.school.lostfound.mapper.LostNoticeMapper;
import com.school.lostfound.mapper.SysMessageMapper;
import com.school.lostfound.service.MessageService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/**
 * 物品「重新公开」时反向回捞寻物启事。
 *
 * 场景：认领人在现场发现不是自己的东西，取消认领；或 30 天没来取件被释放——
 * 物品回到「公开待认领」，但曾经发过寻物启事的失主并不知道它回来了。
 * 这里按与详情页一致的匹配规则（MatchScorer）重算一遍，命中就给启事作者发站内信。
 *
 * 独立成组件而不是塞进 ClaimService，是为了避免 ClaimService ↔ LostNoticeService 循环依赖。
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class RepublishNoticeMatcher {

    /** 站内信业务类型：物品重新公开，命中你的寻物启事 */
    public static final String BIZ_TYPE = "NOTICE_REMATCH";

    /** 一次最多回捞多少条进行中的启事，避免全表扫 */
    private static final int MAX_NOTICES = 200;

    private final LostNoticeMapper lostNoticeMapper;
    private final SysMessageMapper sysMessageMapper;
    private final MessageService messageService;

    /**
     * @return 实际发出的提醒条数
     */
    public int onItemRepublished(FoundItem item) {
        if (item == null || item.getId() == null) {
            return 0;
        }
        try {
            List<LostNotice> notices = lostNoticeMapper.selectList(new LambdaQueryWrapper<LostNotice>()
                    .eq(LostNotice::getStatus, 0)
                    .orderByDesc(LostNotice::getCreatedAt)
                    .last("LIMIT " + MAX_NOTICES));
            if (notices.isEmpty()) {
                return 0;
            }

            int sent = 0;
            for (LostNotice notice : notices) {
                // 自己发的启事、自己送交的物品不用提醒自己
                if (notice.getPublisherId() == null || notice.getPublisherId().equals(item.getFounderId())) {
                    continue;
                }
                List<String> reasons = new ArrayList<>();
                int score = MatchScorer.score(notice, item, reasons);
                if (score < MatchScorer.NOTIFY_THRESHOLD) {
                    continue;
                }
                if (alreadyNotified(notice.getId(), item.getId(), notice.getPublisherId())) {
                    continue;
                }
                String content = "你发布的寻物启事「" + notice.getTitle() + "」可能对应一件刚重新开放认领的物品："
                        + "「" + item.getTitle() + "」。" + String.join("、", reasons) + "（匹配分 " + score + "）。"
                        + "物品此前的认领已被取消，现在可以重新提交认领申请。";
                messageService.push(notice.getPublisherId(), "寻物启事可能匹配上了 · 物品重新开放", content,
                        BIZ_TYPE, item.getId(), null);
                sent++;
            }
            if (sent > 0) {
                log.info("物品重新公开回捞完成：itemId={}, 提醒 {} 位启事发布者", item.getId(), sent);
            }
            return sent;
        } catch (Exception e) {
            // 回捞失败不能影响「重新公开」这个主流程
            log.warn("物品重新公开回捞失败（不影响主流程）：itemId={}, err={}", item.getId(), e.getMessage());
            return 0;
        }
    }

    private boolean alreadyNotified(Long noticeId, Long itemId, Long userId) {
        Long exists = sysMessageMapper.selectCount(new LambdaQueryWrapper<SysMessage>()
                .eq(SysMessage::getBizType, BIZ_TYPE)
                .eq(SysMessage::getRelatedItemId, itemId)
                .eq(SysMessage::getUserId, userId));
        return exists != null && exists > 0;
    }
}