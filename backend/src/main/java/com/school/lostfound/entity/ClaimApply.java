package com.school.lostfound.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName("claim_apply")
public class ClaimApply {
    @TableId(type = IdType.AUTO)
    private Long id;

    private Long itemId;

    private Long sourceNoticeId;

    private Long claimerId;

    private String answer;

    private Integer applyStatus;

    /** 贵重物品取件码：审核通过时生成，仅认领人可见；取件后失效 */
    private String pickupCode;

    /** 1=由管理员代审（审核人不是发布人）：先提醒发布人，本单不发认领积分 */
    private Integer reviewedByAdmin;

    private String rejectReason;

    private Integer rejectCount;

    private Integer confidenceScore;

    private Integer lowConfidence;

    private String confidenceReason;

    /** 置信度来源：AI=模型判读，RULE=规则算法估分 */
    private String confidenceSource;

    private LocalDateTime pickupTime;

    private String pickupPhoto;

    private String pickupSignature;

    private Integer creditIssued;

    private Integer creditRollback;

    /** 审核 SLA 催办次数（待审超 24h 提醒点位、超 48h 升级管理员，单笔最多 3 次） */
    private Integer reviewRemindCount;

    /** 最近一次审核催办时间 */
    private LocalDateTime reviewRemindedAt;

    /** 认领人现场取消认领的次数（同一物品累计满 2 次锁 24 小时，防恶意占坑） */
    private Integer cancelCount;

    /** 取消满 2 次后的锁定截止时间，为空表示未锁定 */
    private LocalDateTime cancelLockedUntil;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
