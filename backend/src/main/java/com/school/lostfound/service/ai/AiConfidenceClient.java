package com.school.lostfound.service.ai;

import java.util.List;
import java.util.Optional;

/** 语义判读通道：拿不到模型、超时、解析失败都必须返回 Optional.empty()，由调用方降级 */
public interface AiConfidenceClient {

    Optional<AiVerdict> judge(String itemTitle, String itemDesc, String question,
                              String referenceAnswer, String answer, List<String> history);

    String providerName();
}