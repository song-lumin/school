package com.school.lostfound.dto;

import lombok.Data;

import java.util.List;

/**
 * 批量补题：给没有参考答案的老物品一次性补上防伪问题与答案。
 * 每行单独校验，坏行跳过不影响其它行 —— 补题是个补账动作，不能因为一条填错整批回滚。
 */
@Data
public class BatchQuestionRequest {

    private List<Row> items;

    @Data
    public static class Row {
        private Long itemId;
        private String claimQuestion;
        private String referenceAnswer;
    }
}