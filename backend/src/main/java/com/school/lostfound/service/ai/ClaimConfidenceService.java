package com.school.lostfound.service.ai;

import com.school.lostfound.config.ConfidenceProperties;
import com.school.lostfound.service.ClaimConfidenceAnalyzer;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/**
 * 置信度总入口：AI 判读优先，规则算法兜底，两者取保守值。
 *
 * <p>三条硬约束：
 * <ol>
 *   <li>模型只给建议分与理由，通过与否仍由点位负责人点；</li>
 *   <li>任何异常（超时、连不上、JSON 不合法）都静默降级到规则算法，认领流程不因 AI 失败而中断；</li>
 *   <li>最终分 = min(模型分, 规则分 + 15)，防止模型把「抄题面」的答案吹成 95 分。</li>
 * </ol>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ClaimConfidenceService {

    private final ConfidenceProperties props;
    private final ObjectProvider<AiConfidenceClient> aiClientProvider;
    private final RedisTemplate<String, Object> redisTemplate;

    private static final Pattern PHONE = Pattern.compile("1[3-9]\\d{9}");
    private static final Pattern STUDENT_NO = Pattern.compile("\\b(20\\d{8}|\\d{10,12})\\b");

    /** 判读结果：source=AI 表示模型参与了，RULE 表示纯规则估分 */
    public record Judgement(int score, boolean lowConfidence, String reason, String source) {
    }

    public Judgement judge(String answer, String itemTitle, String itemDesc, String question,
                           String referenceAnswer, int creditScore, int successCount, int rejectCount,
                           List<String> history) {
        ClaimConfidenceAnalyzer.Analysis rule = ClaimConfidenceAnalyzer.analyze(
                answer, itemTitle, itemDesc, referenceAnswer, creditScore, successCount, rejectCount);

        if (!props.isEnabled() || !StringUtils.hasText(referenceAnswer) || !StringUtils.hasText(answer)) {
            return new Judgement(rule.score(), rule.lowConfidence(), rule.reason(), "RULE");
        }
        // provider 配错时不会注册任何模型客户端：这里取不到就直接走规则算法，不影响启动
        AiConfidenceClient aiClient = aiClientProvider.getIfAvailable();
        if (aiClient == null) {
            return new Judgement(rule.score(), rule.lowConfidence(), rule.reason(), "RULE");
        }

        // 送模型前脱敏：手机号、学号一律掩码，答案原文不落外部日志
        String safeAnswer = mask(answer.trim());
        String safeRef = mask(referenceAnswer.trim());
        String safeQuestion = mask(question == null ? "" : question.trim());
        List<String> safeHistory = new ArrayList<>();
        if (history != null) {
            for (String h : history) {
                if (StringUtils.hasText(h)) safeHistory.add(mask(h.trim()));
            }
        }

        String cacheKey = cacheKey(safeQuestion, safeRef, safeAnswer);
        Optional<AiVerdict> cached = readCache(cacheKey);
        Optional<AiVerdict> verdictOpt = cached.isPresent()
                ? cached
                : aiClient.judge(itemTitle, itemDesc, safeQuestion, safeRef, safeAnswer, safeHistory);

        if (verdictOpt.isEmpty()) {
            return new Judgement(rule.score(), rule.lowConfidence(),
                    rule.reason() + "（AI 未响应，按规则算法估分）", "RULE");
        }

        AiVerdict verdict = verdictOpt.get();
        boolean diverged = false;
        if (props.isDoubleCheck()) {
            // 双跑校准：本地小模型对边界样本不稳定，两次不一致就不给高分，直接转人工
            Optional<AiVerdict> second = aiClient.judge(itemTitle, itemDesc, safeQuestion, safeRef, safeAnswer, safeHistory);
            if (second.isPresent()) {
                if (!second.get().normalizedVerdict().equals(verdict.normalizedVerdict())) {
                    diverged = true;
                    verdict = new AiVerdict("partial", Math.min(verdict.confidence(), second.get().confidence()),
                            verdict.matchedPoints(), verdict.conflictPoints(),
                            verdict.reason() + "；第二次判读结论不同");
                } else {
                    writeCache(cacheKey, verdict);
                }
            }
        } else {
            writeCache(cacheKey, verdict);
        }

        String v = verdict.normalizedVerdict();
        int aiScore;
        switch (v) {
            case "match" -> {
                aiScore = clamp(Math.max(80, verdict.confidence()), 80, 100);
                // 与规则严重背离（规则认定抄题面/冲突）时不给高分
                if (rule.copiedItemText() || rule.referenceConflict()) aiScore = Math.min(aiScore, 65);
            }
            case "mismatch" -> aiScore = clamp(verdict.confidence(), 0, 39);
            default -> aiScore = clamp(verdict.confidence(), 50, 79);
        }

        int finalScore = (int) Math.max(0, Math.min(100,
                Math.min(aiScore, rule.score() + 15)));
        // 低置信标记：分数过低、模型判不一致、两次分歧，或规则认定抄题面/事实冲突 —— 都提醒点位人工核对
        boolean low = finalScore < 40 || "mismatch".equals(v) || diverged
                || rule.copiedItemText() || rule.referenceConflict();

        return new Judgement(finalScore, low, buildReason(verdict, rule.score(), finalScore, diverged), "AI");
    }

    private String buildReason(AiVerdict verdict, int ruleScore, int finalScore, boolean diverged) {
        StringBuilder sb = new StringBuilder("AI 判读：");
        if (StringUtils.hasText(verdict.reason())) {
            sb.append(verdict.reason());
        } else {
            sb.append(verdict.normalizedVerdict());
        }
        if (!verdict.matchedPoints().isEmpty()) {
            sb.append("｜命中：").append(String.join("、", limit(verdict.matchedPoints())));
        }
        if (!verdict.conflictPoints().isEmpty()) {
            sb.append("｜冲突：").append(String.join("、", limit(verdict.conflictPoints())));
        }
        if (diverged) sb.append("｜模型两次判断不一致，已转人工");
        sb.append("（规则估分 ").append(ruleScore).append("，取保守分 ").append(finalScore).append("）");
        return sb.toString();
    }

    private List<String> limit(List<String> list) {
        return list.size() <= 3 ? list : list.subList(0, 3);
    }

    private int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }

    private String mask(String text) {
        if (!StringUtils.hasText(text)) return text;
        String masked = PHONE.matcher(text).replaceAll("[手机号]");
        return STUDENT_NO.matcher(masked).replaceAll("[学号]");
    }

    private String cacheKey(String question, String ref, String answer) {
        String raw = props.getModel() + "|" + question + "|" + ref + "|" + answer;
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(raw.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder("conf:");
            for (int i = 0; i < 16; i++) sb.append(String.format("%02x", hash[i]));
            return sb.toString();
        } catch (Exception e) {
            return "conf:" + Integer.toHexString(raw.hashCode());
        }
    }

    private Optional<AiVerdict> readCache(String key) {
        try {
            Object cached = redisTemplate.opsForValue().get(key);
            if (cached instanceof Map<?, ?> map) {
                Object verdict = map.get("verdict");
                Object confidence = map.get("confidence");
                List<String> matched = toStringList(map.get("matched"));
                List<String> conflict = toStringList(map.get("conflict"));
                Object reason = map.get("reason");
                if (verdict != null) {
                    AiVerdict ai = new AiVerdict(String.valueOf(verdict),
                            confidence instanceof Number n ? n.intValue() : 60,
                            matched, conflict, reason == null ? "" : String.valueOf(reason));
                    if (ai.isValid()) return Optional.of(ai);
                }
            }
        } catch (Exception e) {
            log.debug("置信度缓存读取失败：{}", e.getMessage());
        }
        return Optional.empty();
    }

    private void writeCache(String key, AiVerdict verdict) {
        try {
            Map<String, Object> value = new LinkedHashMap<>();
            value.put("verdict", verdict.normalizedVerdict());
            value.put("confidence", verdict.confidence());
            value.put("matched", verdict.matchedPoints());
            value.put("conflict", verdict.conflictPoints());
            value.put("reason", verdict.reason());
            redisTemplate.opsForValue().set(key, value, props.getCacheDays(), TimeUnit.DAYS);
        } catch (Exception e) {
            log.debug("置信度缓存写入失败：{}", e.getMessage());
        }
    }

    @SuppressWarnings("unchecked")
    private List<String> toStringList(Object value) {
        List<String> list = new ArrayList<>();
        if (value instanceof List<?> raw) {
            for (Object o : raw) {
                if (o != null) list.add(String.valueOf(o));
            }
        }
        return list;
    }
}