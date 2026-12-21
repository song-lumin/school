package com.school.lostfound.service.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.school.lostfound.config.ConfidenceProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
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
 * 本地 Ollama 判读通道（默认 qwen2.5:3b）。
 * 走 /api/chat + format=json + temperature=0；拿不到结构化结果就当没拿到，交给规则算法。
 * 两点工程细节：
 * 1) HttpClient 复用（每次 new 会重开 TCP，首请求多花几秒）；
 * 2) 启动完成后后台预热一次，把模型读进内存、把连接建好，避免第一位用户的判读卡 15-30 秒。
 */
@Slf4j
@Component
@RequiredArgsConstructor
@ConditionalOnProperty(name = "ai.confidence.provider", havingValue = "ollama", matchIfMissing = true)
public class OllamaConfidenceClient implements AiConfidenceClient {

    private final ConfidenceProperties props;
    private final ObjectMapper objectMapper = new ObjectMapper();
    private volatile HttpClient httpClient;

    @Override
    public String providerName() {
        return "ollama:" + props.getModel();
    }

    /** 启动后异步预热：只为了让第一次真实判读不用等模型加载。失败就当没事，用户请求时再降级。 */
    @EventListener(ApplicationReadyEvent.class)
    public void warmUpOnStartup() {
        if (!props.isEnabled()) return;
        Thread t = new Thread(() -> {
            try {
                long start = System.currentTimeMillis();
                String body = objectMapper.writeValueAsString(buildRequestBody("warmup", 1));
                HttpResponse<String> resp = client().send(request(body), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
                log.info("AI 预热完成：HTTP {}，耗时 {} ms，模型 {}",
                        resp.statusCode(), System.currentTimeMillis() - start, props.getModel());
            } catch (Exception e) {
                log.info("AI 预热跳过（不影响判读，首次请求会稍慢）：{}", e.getMessage());
            }
        }, "ai-confidence-warmup");
        t.setDaemon(true);
        t.start();
    }

    @Override
    public Optional<AiVerdict> judge(String itemTitle, String itemDesc, String question,
                                     String referenceAnswer, String answer, List<String> history) {
        if (!StringUtils.hasText(referenceAnswer) || !StringUtils.hasText(answer)) {
            return Optional.empty();
        }
        try {
            String userPrompt = AiPrompt.buildUserPrompt(itemTitle, itemDesc, question, referenceAnswer, answer, history);
            HttpResponse<String> response = client().send(
                    request(objectMapper.writeValueAsString(buildRequestBody(userPrompt, 220))),
                    HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            if (response.statusCode() != 200) {
                log.warn("AI 判读失败：Ollama 返回 HTTP {}", response.statusCode());
                return Optional.empty();
            }
            JsonNode root = objectMapper.readTree(response.body());
            String content = root.path("message").path("content").asText("");
            if (!StringUtils.hasText(content)) {
                log.warn("AI 判读失败：Ollama 响应没有 content");
                return Optional.empty();
            }
            Optional<AiVerdict> verdict = AiPrompt.parseVerdict(content);
            if (verdict.isEmpty()) log.warn("AI 判读返回了非预期结论：{}", content);
            return verdict;
        } catch (Exception e) {
            log.warn("AI 判读异常，降级规则算法：{}", e.getMessage());
            return Optional.empty();
        }
    }

    private HttpClient client() {
        HttpClient c = httpClient;
        if (c == null) {
            synchronized (this) {
                if (httpClient == null) {
                    httpClient = HttpClient.newBuilder()
                            .connectTimeout(Duration.ofMillis(Math.min(3000, props.getTimeoutMs())))
                            .build();
                }
                c = httpClient;
            }
        }
        return c;
    }

    private HttpRequest request(String body) {
        return HttpRequest.newBuilder()
                .uri(URI.create(AiPrompt.trimSlash(props.getBaseUrl(), "http://ollama:11434") + "/api/chat"))
                .timeout(Duration.ofMillis(props.getTimeoutMs()))
                .header("Content-Type", "application/json; charset=utf-8")
                .POST(HttpRequest.BodyPublishers.ofString(body, StandardCharsets.UTF_8))
                .build();
    }

    private Map<String, Object> buildRequestBody(String userPrompt, int numPredict) {
        Map<String, Object> systemMsg = Map.of("role", "system", "content", AiPrompt.SYSTEM_PROMPT);
        Map<String, Object> userMsg = Map.of("role", "user", "content", userPrompt);
        Map<String, Object> options = new LinkedHashMap<>();
        options.put("temperature", 0);
        options.put("num_predict", numPredict);
        options.put("top_p", 0.9);

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("model", props.getModel());
        body.put("messages", List.of(systemMsg, userMsg));
        body.put("stream", false);
        body.put("format", "json");
        // 让模型留在内存里，别每次判读都冷启动（冷启动 13-29 秒，热态 3-5 秒）
        if (StringUtils.hasText(props.getKeepAlive())) {
            body.put("keep_alive", props.getKeepAlive());
        }
        body.put("options", options);
        return body;
    }
}