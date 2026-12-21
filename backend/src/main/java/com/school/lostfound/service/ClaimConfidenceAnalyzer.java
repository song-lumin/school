package com.school.lostfound.service;

import org.springframework.util.StringUtils;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/**
 * 认领置信度（规则档）：0-100 分。
 *
 * <p>口径（100 = 参考答案 50 + 描述关联 20 + 信用 15 + 历史 15）：
 * <ul>
 *   <li>参考答案是最强信号：命中给满分档，明确冲突直接压到 35 分以下并标低置信；</li>
 *   <li>描述关联只做辅助，且「几乎把题面抄一遍」的答案打折，避免抄描述比答对得分高；</li>
 *   <li>信用分只做上下压制，不再无条件白送 25 分，新注册用户不吃亏；</li>
 *   <li>短答案（「王」「浅灰」「3821」）走字符级比对，不依赖二元组，否则长度 1 的答案永远 0 分。</li>
 * </ul>
 * 这是一个纯规则算法，作为 AI 判读不可用时的兜底，也被 AI 结果做上限约束。
 */
public final class ClaimConfidenceAnalyzer {

    /** 权重：参考答案 / 描述关联 / 信用 / 历史 */
    private static final double W_REF = 0.50;
    private static final double W_DESC = 0.20;
    private static final double W_CREDIT = 0.15;
    private static final double W_HISTORY = 0.15;

    private static final String[] GENERIC_ANSWERS = {
            "不知道", "忘了", "不记得", "不清楚", "没注意", "不知道啊", "猜的", "随便", "忘了啊", "记不清"
    };

    private ClaimConfidenceAnalyzer() {
    }

    public static Analysis analyze(String answer, String itemTitle, String itemDesc, String referenceAnswer,
                                   int creditScore, int successCount, int rejectCount) {
        String ans = normalize(answer);
        if (ans.isEmpty()) {
            return new Analysis(0, true, "回答为空，建议人工核验", false, false, false);
        }

        String ref = normalize(referenceAnswer);
        String itemText = normalize((itemTitle == null ? "" : itemTitle) + " " + (itemDesc == null ? "" : itemDesc));

        // ── 1. 参考答案分（0 或 -1 表示无参考答案，权重让给其他项）
        double refFraction = -1;
        boolean conflict = false;
        boolean refHit = false;
        if (!ref.isEmpty()) {
            refFraction = compareWithReference(ans, ref);
            if (refFraction >= 0.8) {
                refHit = true;
            } else if (refFraction <= 0.0 && !isGeneric(ans)) {
                // 一个有效信息都没命中：视为与参考答案冲突（差一个字的「浅灰/浅灰蓝」靠字符重叠会被算进部分命中，不会误判）
                conflict = true;
            }
        }

        // ── 2. 描述关联（0-1），抄题面打折
        double descFraction = descriptionOverlap(ans, itemText);
        boolean copiedItemText = ans.length() >= 8 && descFraction >= 0.8;
        if (copiedItemText) {
            descFraction *= 0.5;
        }

        // ── 3. 信用分（-1 至 1）：正向按 50 分封顶换算，负分才扣
        double creditFraction;
        if (creditScore >= 0) {
            creditFraction = Math.min(1.0, creditScore / 50.0);
        } else {
            creditFraction = -Math.min(1.0, Math.abs(creditScore) / 10.0);
        }

        // ── 4. 历史（-1 至 1）
        double historyFraction = Math.min(1.0, successCount * 0.2) - Math.min(1.0, rejectCount * 0.25);

        double score;
        if (refFraction < 0) {
            // 没有参考答案（历史遗留物品）：把 50 分权重按比例摊给描述、信用、历史
            double rest = W_DESC + W_CREDIT + W_HISTORY;
            score = 100 * (W_DESC / rest * descFraction + W_CREDIT / rest * creditFraction
                    + W_HISTORY / rest * historyFraction);
        } else {
            score = 100 * (W_REF * refFraction + W_DESC * descFraction
                    + W_CREDIT * creditFraction + W_HISTORY * historyFraction);
        }

        if (conflict) {
            score = Math.min(score, 35);
        }
        int finalScore = (int) Math.max(0, Math.min(100, Math.round(score)));
        boolean low = finalScore < 40 || conflict;

        return new Analysis(finalScore, low, buildReason(finalScore, refHit, conflict, copiedItemText,
                refFraction, creditScore, successCount, rejectCount, ref.isEmpty()), refHit, conflict, copiedItemText);
    }

    /** 兼容旧调用（无标题/描述分离、无参考答案） */
    public static Analysis analyze(String answer, String itemText, int creditScore, int successCount, int rejectCount) {
        return analyze(answer, itemText, "", null, creditScore, successCount, rejectCount);
    }

    /** 只看「答案是否指向参考答案」：短答案用包含判定，长答案用字符重叠 */
    private static double compareWithReference(String ans, String ref) {
        if (ans.equals(ref)) return 1.0;
        // 双向包含：「王」⊂「姓王」、 「3821」⊂「尾号3821」
        if (ans.contains(ref) || ref.contains(ans)) {
            return Math.min(ans.length(), ref.length()) >= 2 ? 0.9 : 0.85;
        }
        Set<Character> ansChars = chars(ans);
        Set<Character> refChars = chars(ref);
        if (ansChars.isEmpty()) return 0;
        long hit = ansChars.stream().filter(refChars::contains).count();
        double ratio = (double) hit / ansChars.size();
        if (ratio >= 0.75) return 0.8;
        if (ratio >= 0.5) return 0.55;
        if (ratio >= 0.25) return 0.25;
        return 0.0;
    }

    /** 答案与物品描述的二元组覆盖率 */
    private static double descriptionOverlap(String ans, String itemText) {
        Set<String> ansBigrams = bigrams(ans);
        if (ansBigrams.isEmpty()) {
            // 单字答案没有二元组，退化为「这个字是否出现在描述里」
            return itemText.contains(ans) ? 1.0 : 0.0;
        }
        Set<String> textBigrams = bigrams(itemText);
        long overlap = ansBigrams.stream().filter(textBigrams::contains).count();
        return (double) overlap / ansBigrams.size();
    }

    private static boolean isGeneric(String ans) {
        for (String g : GENERIC_ANSWERS) {
            if (ans.contains(g)) return true;
        }
        return false;
    }

    private static String buildReason(int score, boolean refHit, boolean conflict, boolean copied,
                                      double refFraction, int credit, int success, int reject, boolean noRef) {
        StringBuilder sb = new StringBuilder();
        if (noRef) {
            sb.append("该物品未登记参考答案，只能按描述与信用估分");
        } else if (conflict) {
            sb.append("回答未命中点位参考答案的关键信息，疑似不符");
        } else if (refHit) {
            sb.append("与点位参考答案一致");
        } else if (refFraction >= 0.5) {
            sb.append("与点位参考答案部分一致");
        } else if (refFraction > 0) {
            sb.append("仅个别字词与参考答案接近");
        } else {
            sb.append("与参考答案关联较弱");
        }
        if (copied) sb.append("；答案与物品描述高度重复，疑似复述题面");
        if (credit < 0) sb.append("；诚信分为负");
        else if (credit < 10) sb.append("；信用分偏低");
        if (success > 0) sb.append("；该用户有").append(success).append("次成功认领记录");
        if (reject > 0) sb.append("；本物品已被驳回").append(reject).append("次");
        sb.append("；规则估分 ").append(score);
        if (score < 40) sb.append("，建议人工重点核验");
        return sb.toString();
    }

    private static String normalize(String value) {
        if (!StringUtils.hasText(value)) return "";
        String s = value.toLowerCase(Locale.ROOT);
        // 全角转半角 + 去空白 + 去常见标点，让「浅灰。」与「浅灰」等价
        StringBuilder sb = new StringBuilder(s.length());
        for (char c : s.toCharArray()) {
            if (c >= '！' && c <= '～') c = (char) (c - 0xFEE0);
            if (c == 0x3000) c = ' ';
            if (Character.isWhitespace(c)) continue;
            if ("，。、；：？！“”‘’（）【】《》,.;:?!\"'()[]{}<>-_/\\|".indexOf(c) >= 0) continue;
            sb.append(c);
        }
        return sb.toString();
    }

    private static Set<Character> chars(String value) {
        Set<Character> set = new HashSet<>();
        for (char c : value.toCharArray()) set.add(c);
        return set;
    }

    private static Set<String> bigrams(String value) {
        Set<String> result = new HashSet<>();
        for (int i = 0; i + 1 < value.length(); i++) result.add(value.substring(i, i + 2));
        return result;
    }

    public record Analysis(int score, boolean lowConfidence, String reason,
                           boolean referenceHit, boolean referenceConflict, boolean copiedItemText) {
    }
}