package com.school.lostfound.service.ai;

/**
 * 一次模型判读的结果。模型只给建议，不给决定。
 *
 * @param verdict        match / partial / mismatch
 * @param confidence     模型自评置信度 0-100（仅参考，最终分由服务层映射）
 * @param matchedPoints  命中点，例如「回答的『王』与参考答案一致」
 * @param conflictPoints 冲突点，例如「参考答案是『王』，回答是『李』」
 * @param reason         一句话理由
 */
public record AiVerdict(String verdict, int confidence, java.util.List<String> matchedPoints,
                        java.util.List<String> conflictPoints, String reason) {

    public boolean isValid() {
        if (verdict == null) return false;
        String v = verdict.trim().toLowerCase();
        return v.equals("match") || v.equals("partial") || v.equals("mismatch");
    }

    public String normalizedVerdict() {
        return verdict == null ? "partial" : verdict.trim().toLowerCase();
    }
}