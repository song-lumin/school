package com.school.lostfound.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class ClaimApplyRequest {
    @NotNull(message = "物品ID不能为空")
    private Long itemId;

    @NotBlank(message = "问题答案不能为空")
    @Size(max = 500, message = "答案最多 500 字，写关键特征就行")
    private String answer;
}
