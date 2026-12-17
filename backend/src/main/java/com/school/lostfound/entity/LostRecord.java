package com.school.lostfound.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

/**
 * 丢失档案：判为丢失之后，这一件「什么时候丢、谁判的、失主是谁、怎么联系、通知过几次、
 * 谁取走的」都记在这一条上。一件物品只有一份档案（item_id 唯一）。
 */
@Data
@TableName("lost_record")
public class LostRecord {

    @TableId(type = IdType.AUTO)
    private Long id;

    private Long itemId;

    private Long dropPointId;

    /** 何时判为丢失 */
    private LocalDateTime lostAt;

    /** 判丢经办人 */
    private Long lostBy;

    /** DISPUTE / POINT / AUTO / BACKFILL */
    private String lostSource;

    private String lostReason;

    /** 失主（平台用户）；未认领过时为空，取走时可补登 */
    private Long ownerUserId;

    /** 失主称呼（现场登记） */
    private String ownerName;

    /** 失主联系电话（现场登记，站内没有账号时用它联系人） */
    private String ownerPhone;

    /** PLATFORM / OFFLINE / NONE（由「有没有账号 / 有没有电话」自动推导） */
    private String contactChannel;

    private String ownerNote;

    /** 失主自己补的丢失经过（时间 / 地点 / 描述），只有他本人能写 */
    private LocalDateTime selfLostAt;

    private String selfLostPlace;

    private String selfLostDesc;

    private LocalDateTime selfSubmittedAt;

    private Integer notifyCount;

    private LocalDateTime firstNotifiedAt;

    private LocalDateTime lastNotifiedAt;

    private LocalDateTime recoveredAt;

    private Long recoveredBy;

    private LocalDateTime takenAt;

    private Long takenBy;

    /** 实际取走人（平台用户，可空） */
    private Long takerUserId;

    private String takerName;

    private String handoverNote;

    /** TAKEN / ARCHIVED / VOIDED */
    private String closeType;

    private LocalDateTime closedAt;

    private String closeNote;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}