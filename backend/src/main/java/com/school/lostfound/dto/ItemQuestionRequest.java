package com.school.lostfound.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

/**
 * 改题：招领已经公开之后，点位负责人或系统管理员重新拟定防伪问题与参考答案。
 * 用途是「题出得不好」而不是「补流程」—— 入库时题目是必填的，这里只做修正。
 */
@Data
public class ItemQuestionRequest {

    @NotBlank(message = "防伪问题不能为空")
    @Size(max = 500, message = "防伪问题最多 500 字")
    private String claimQuestion;

    @NotBlank(message = "参考答案不能为空")
    @Size(max = 5000, message = "参考答案最多 5000 字")
    private String referenceAnswer;
}