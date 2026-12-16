package com.school.lostfound.service.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.school.lostfound.config.ConfidenceProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * OpenAI 兼容通道：智谱 GLM-4-Flash、硅基流动、DeepSeek、Moonshot、本地 llama.cpp 等都走这套接口。
 *
 * <p>换供应商只改配置，不改代码：
 * <pre>
 * ai.confidence.provider=openai
 * ai.confidence.base-url=https://open.bigmodel.cn/api/paas/v4
 * ai.confidence.model=glm-4-flash
 * ai.confidence.api-key=${AI_CONFIDENCE_API_KEY}
 * </pre>
 * 没有 key、超时、返回不是 JSON，一律返回 empty，由上层降级到规则算法。
 */
@Slf4j
@Component
@RequiredArgsConstructor
@ConditionalOnProperty(name = "ai.confidence.provider", havingValue = "openai")
public class OpenAiCompatibleConfidenceClient implements AiConfidenceClient {

    private final ConfidenceProperties props;
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    public String providerName() {
        return "openai:" + props.getModel();
    }

    @Override
    public Optional<AiVerdict> judge(String itemTitle, String itemDesc, String question,
                                     String referenceAnswer, String answer, List<String> history) {
        if (!StringUtils.hasText(props.getApiKey())) {
            log.debug("AI 判读跳过：未配置 api-key");
            return Optional.empty();
        }
        if (!StringUtils.hasText(referenceAnswer) || !StringUtils.hasText(answer)) {
            return Optional.empty();
        }
        try {
            String userPrompt = AiPrompt.buildUserPrompt(itemTitle, itemDesc, question, referenceAnswer, answer, history);
            String body = objectMapper.writeValueAsString(buildRequestBody(userPrompt));

            HttpClient client = HttpClient.newBuilder()
                    .connectTimeout(Duration.ofMillis(Math.min(3000, props.getTimeoutMs())))
                    .build();
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(AiPrompt.trimSlash(props.getBaseUrl(), "https://open.bigmodel.cn/api/paas/v4") + "/chat/completions"))
                    .timeout(Duration.ofMillis(props.getTimeoutMs()))
                    .header("Content-Type", "application/json; charset=utf-8")
                    .header("Authorization", "Bearer " + props.getApiKey().trim())
                    .POST(HttpRequest.BodyPublishers.ofString(body, StandardCharsets.UTF_8))
                    .build();

            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            if (response.statusCode() != 200) {
                log.warn("AI 判读失败：云模型返回 HTTP {}，{}", response.statusCode(),
                        AiPrompt.truncate(response.body(), 200));
                return Optional.empty();
            }
            JsonNode root = objectMapper.readTree(response.body());
            String content = root.path("choices").path(0).path("message").path("content").asText("");
            Optional<AiVerdict> verdict = AiPrompt.parseVerdict(content);
            if (verdict.isEmpty()) log.warn("AI 判读返回了非预期结论：{}", AiPrompt.truncate(content, 300));
            return verdict;
        } catch (Exception e) {
            log.warn("AI 判读异常，降级规则算法：{}", e.getMessage());
            return Optional.empty();
        }
    }

    private Map<String, Object> buildRequestBody(String userPrompt) {
        Map<String, Object> systemMsg = Map.of("role", "system", "content", AiPrompt.SYSTEM_PROMPT);
        Map<String, Object> userMsg = Map.of("role", "user", "content", userPrompt);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("model", props.getModel());
        body.put("messages", List.of(systemMsg, userMsg));
        body.put("temperature", 0);
        body.put("max_tokens", 300);
        body.put("stream", false);
        // 支持 response_format 的供应商会强制输出 JSON；不支持的会忽略该字段
        body.put("response_format", Map.of("type", "json_object"));
        return body;
    }
}