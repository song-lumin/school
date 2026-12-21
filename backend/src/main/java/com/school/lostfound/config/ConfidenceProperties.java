package com.school.lostfound.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * AI 判读配置。默认关闭：没有任何模型可用时，系统仍然按规则算法给分。
 */
@Data
@Component
@ConfigurationProperties(prefix = "ai.confidence")
public class ConfidenceProperties {

    /** 总开关：false 时完全走规则算法，不发起任何网络请求 */
    private boolean enabled = false;

    /** ollama = 本地模型；openai = 任何 OpenAI 兼容云 API（智谱 / 硅基流动 / DeepSeek 等） */
    private String provider = "ollama";

    private String baseUrl = "http://ollama:11434";

    private String model = "qwen2.5:3b";

    /** provider=openai 时必填；为空则该通道直接跳过、走规则算法 */
    private String apiKey = "";

    /** 本地模型在 CPU 上跑，超时给宽一点；超时即降级规则算法 */
    private int timeoutMs = 8000;

    /** 双跑校准：同一输入跑两次，结论不一致就转人工 */
    private boolean doubleCheck = false;

    /** 判读结果缓存天数：同一道题同一个答案不重复算 */
    private int cacheDays = 30;

    /** Ollama 模型在显存/内存里的保留时长，避免每次判读都重新加载（实测冷启动 13-29 秒） */
    private String keepAlive = "2h";
}