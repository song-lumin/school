package com.school.lostfound.service.impl;

import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.LostNotice;
import org.springframework.util.StringUtils;

import java.time.temporal.ChronoUnit;
import java.util.Arrays;
import java.util.List;

/**
 * 寻物启事 × 拾获物品 的匹配打分。
 * 抽成独立工具类是为了两个方向都能用：
 *  - 从启事找物品（启事详情页的智能匹配 smartMatchV2）
 *  - 从物品找启事（物品重新公开时回捞曾经匹配过的失主）
 * 两边用同一套规则，避免出现「页面说匹配上了、通知却说没有」的口径分裂。
 */
public final class MatchScorer {

    public static final long TIME_WINDOW_DAYS = 3;
    public static final int SCORE_TIME_NEAR = 30;
    public static final int SCORE_LOCATION_SIMILAR = 30;
    public static final int SCORE_KEYWORD = 20;

    /** 达到这个分数才算「值得提醒失主」 */
    public static final int NOTIFY_THRESHOLD = SCORE_KEYWORD;

    private MatchScorer() {
    }

    /**
     * @param reasons 命中原因，调用方传空 list 进来由这里填充，便于在页面上展示
     */
    public static int score(LostNotice notice, FoundItem item, List<String> reasons) {
        int score = 0;

        // 时间：拾取时间与丢失时间相差 <= 3 天
        if (notice.getLostTime() != null && item.getFoundTime() != null) {
            long diffDays = Math.abs(ChronoUnit.HOURS.between(notice.getLostTime(), item.getFoundTime())) / 24;
            if (diffDays <= TIME_WINDOW_DAYS) {
                score += SCORE_TIME_NEAR;
                reasons.add("时间相近（相差" + diffDays + "天）");
            }
        }

        // 地点：丢失地点与拾取地点文本相似（互为子串即命中）
        if (StringUtils.hasText(notice.getLostLocation()) && StringUtils.hasText(item.getFoundLocation())) {
            String lost = notice.getLostLocation().replaceAll("\\s+", "");
            String found = item.getFoundLocation().replaceAll("\\s+", "");
            if (lost.contains(found) || found.contains(lost)) {
                score += SCORE_LOCATION_SIMILAR;
                reasons.add("地点相近");
            } else if (hasCommonFragment(lost, found)) {
                score += SCORE_LOCATION_SIMILAR / 2;
                reasons.add("地点部分相近");
            }
        }

        // 关键词：标题/描述与启事标题/描述互含
        String noticeText = normalize(notice.getTitle()) + normalize(notice.getDescription());
        String itemText = normalize(item.getTitle()) + normalize(item.getDescription());
        if (StringUtils.hasText(notice.getTitle())
                && (itemText.contains(normalize(notice.getTitle()))
                || normalize(notice.getTitle()).length() >= 2 && itemText.contains(normalize(notice.getTitle())))) {
            score += SCORE_KEYWORD;
            reasons.add("标题关键词命中");
        } else if (StringUtils.hasText(notice.getDescription()) && notice.getDescription().length() >= 4) {
            String[] descTokens = notice.getDescription().split("[，,。.\\s]+");
            long hits = Arrays.stream(descTokens)
                    .filter(t -> t.length() >= 2)
                    .filter(itemText::contains)
                    .count();
            if (hits > 0) {
                score += SCORE_KEYWORD;
                reasons.add("描述关键词命中");
            }
        }

        return Math.min(score, 100);
    }

    private static boolean hasCommonFragment(String a, String b) {
        for (int i = 0; i + 2 <= a.length(); i++) {
            if (b.contains(a.substring(i, i + 2))) {
                return true;
            }
        }
        return false;
    }

    private static String normalize(String text) {
        return text == null ? "" : text.replaceAll("\\s+", "");
    }
}