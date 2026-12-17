package com.school.lostfound.dto;

import jakarta.validation.constraints.Size;
import lombok.Data;

/** 丢失件取走登记：谁真的把东西拿走了 */
@Data
public class LostTakenRequest {

    /** 实际取走人（平台用户 id）：用于把「认领 +1」结算给对的人；线下路人取走可留空 */
    private Long takerUserId;

    @Size(max = 50, message = "取走人姓名最多 50 字")
    private String takerName;

    @Size(max = 500, message = "交付说明最多 500 字")
    private String handoverNote;
}