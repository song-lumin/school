package com.school.lostfound.service.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * 判读提示词与结果解析的公共实现。
 * Ollama 通道与 OpenAI 兼容通道共用同一套提示词，保证换模型时口径不变。
 */
public final class AiPrompt {

    private AiPrompt() {
    }

    private static final ObjectMapper MAPPER = new ObjectMapper();

    public static final String SYSTEM_PROMPT = """
            你是校园失物招领系统的核验助手。你的唯一任务：判断「失主的回答」是否指向「点位登记的参考答案」，即失主是不是在说同一件物品的同一个特征。
            严格规则：
            1. 只依据给定的「物品标题 / 物品描述 / 防伪问题 / 参考答案」判断，不得引入外部知识，不得猜测、不得脑补。
            2. 参考答案可能是很短的一个词（例如「王」「浅灰」「3821」「龙虾扣」）。
            3. 回答与参考答案指向同一事实（同义、缩写、包含关系、明显笔误）判 match。
            4. 回答只对上一部分，或只描述了物品外观而没回答所问特征，判 partial。
            5. 回答与参考答案明显不同、或答非所问、或含糊推脱（不知道 / 忘了 / 记不清），判 mismatch。
            6. 只输出 JSON，不要解释、不要 markdown 代码块，字段固定为：
            {"verdict":"match|partial|mismatch","confidence":0-100,"matched_points":["..."],"conflict_points":["..."],"reason":"一句话"}
            示例一：参考答案「王」，回答「王」→ {"verdict":"match","confidence":95,"matched_points":["姓氏为王，与参考答案完全一致"],"conflict_points":[],"reason":"回答与参考答案一致"}
            示例二：参考答案「王」，回答「李」→ {"verdict":"mismatch","confidence":92,"matched_points":[],"conflict_points":["参考答案为「王」，回答为「李」"],"reason":"姓氏不一致"}
            示例三：参考答案「王」，回答「白色校园卡右上角浅绿色色块」→ {"verdict":"partial","confidence":60,"matched_points":["复述了物品外观"],"conflict_points":[],"reason":"复述题面但未回答签名姓氏"}
            示例四：参考答案「浅灰」，回答「灰」→ {"verdict":"match","confidence":88,"matched_points":["颜色一致，仅缺修饰词"],"conflict_points":[],"reason":"同义简写"}
            """;

    /** 拼出送给模型的一条 user 消息 */
    public static String buildUserPrompt(String title, String desc, String question,
                                         String referenceAnswer, String answer, List<String> history) {
        StringBuilder sb = new StringBuilder();
        sb.append("物品标题：").append(safe(title)).append('\n');
        sb.append("物品描述：").append(truncate(safe(desc), 300)).append('\n');
        sb.append("防伪问题：").append(safe(question)).append('\n');
        sb.append("参考答案：").append(safe(referenceAnswer)).append('\n');
        sb.append("失主回答：").append(truncate(safe(answer), 300)).append('\n');
        if (history != null && !history.isEmpty()) {
            sb.append("历史参考（同一失主此前在本物品上的回答，仅供参考）：\n");
            for (String h : history) sb.append("- ").append(truncate(h, 80)).append('\n');
        }
        sb.append("请只输出 JSON。");
        return sb.toString();
    }

    /** 解析模型输出；任何不合规都返回 empty，由调用方降级 */
    public static Optional<AiVerdict> parseVerdict(String content) {
        if (!StringUtils.hasText(content)) return Optional.empty();
        try {
            JsonNode node = MAPPER.readTree(stripFence(content));
            String verdict = node.path("verdict").asText("");
            int confidence = node.path("confidence").asInt(60);
            List<String> matched = readStringArray(node.path("matched_points"));
            List<String> conflict = readStringArray(node.path("conflict_points"));
            String reason = node.path("reason").asText("");
            AiVerdict result = new AiVerdict(verdict, Math.max(0, Math.min(100, confidence)), matched, conflict, reason);
            return result.isValid() ? Optional.of(result) : Optional.empty();
        } catch (Exception e) {
            return Optional.empty();
        }
    }

    private static List<String> readStringArray(JsonNode node) {
        List<String> list = new ArrayList<>();
        if (node != null && node.isArray()) {
            node.forEach(n -> {
                String s = n.asText("");
                if (StringUtils.hasText(s)) list.add(s);
            });
        }
        return list;
    }

    /** 模型偶尔会把 JSON 包在 ```json 里，这里剥掉 */
    public static String stripFence(String content) {
        String s = content == null ? "" : content.trim();
        if (s.startsWith("```")) {
            int firstNewline = s.indexOf('\n');
            if (firstNewline > 0) s = s.substring(firstNewline + 1);
            if (s.endsWith("```")) s = s.substring(0, s.length() - 3);
        }
        return s.trim();
    }

    public static String safe(String value) {
        return value == null ? "" : value.trim();
    }

    public static String truncate(String value, int max) {
        if (value == null) return "";
        return value.length() <= max ? value : value.substring(0, max) + "…";
    }

    public static String trimSlash(String baseUrl, String fallback) {
        String u = (baseUrl == null || baseUrl.isBlank()) ? fallback : baseUrl.trim();
        return u.endsWith("/") ? u.substring(0, u.length() - 1) : u;
    }
}