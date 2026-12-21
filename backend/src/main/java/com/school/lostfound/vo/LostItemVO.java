package com.school.lostfound.vo;

import lombok.Data;

import java.time.LocalDateTime;

/** 丢失管理一条记录：物品被判为「丢失待查」之后的所有情况 */
@Data
public class LostItemVO {
    private Long id;
    private String title;
    private String category;
    private String coverImage;
    private Integer itemStatus;
    private Long pointId;
    private String pointName;
    private LocalDateTime lostAt;
    private LocalDateTime lostRecoveredAt;
    /** 失主已取走时间，非空即「已取走」 */
    private LocalDateTime takenAt;
    /** 3 天催办时间，非空表示站点已被提醒过 */
    private LocalDateTime lostRemindAt;
    /** 系统自动归档时间 */
    private LocalDateTime autoArchivedAt;
    private LocalDateTime takedownAt;
    private String takedownReason;
    private Long disputeId;
    private Integer disputeStatus;
    private String siteVerdict;
    private String founderName;
    /** 站点保管督办单号（未认定则为 null） */
    private Long liabilityId;
    /** 0 待处置 1 已处置 */
    private Integer liabilityStatus;

    /** 丢失档案：档案号（未建则为 null） */
    private Long recordId;
    /** 档案里的失主（平台用户） */
    private Long ownerUserId;
    private String ownerName;
    /** 失主联系电话（现场登记，可能为空） */
    private String ownerPhone;
    /** PLATFORM / OFFLINE / NONE */
    private String contactChannel;
    /** 已向失主发出通知几次 */
    private Integer notifyCount;
    /** 取走登记：实际取走人姓名 */
    private String takerName;
    /** 档案结案类型：TAKEN / ARCHIVED / VOIDED */
    private String closeType;
}
