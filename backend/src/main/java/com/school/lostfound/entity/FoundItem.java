package com.school.lostfound.entity;

import com.baomidou.mybatisplus.annotation.*;
import com.baomidou.mybatisplus.extension.handlers.JacksonTypeHandler;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

@Data
@TableName(value = "found_item", autoResultMap = true)
public class FoundItem {
    @TableId(type = IdType.AUTO)
    private Long id;

    private String title;

    private String category;

    private String description;

    private String foundLocation;

    private LocalDateTime foundTime;

    /** 拾取时间的模糊描述（如「周三傍晚左右」），选填；有值时优先于精确时间展示 */
    private String foundTimeText;

    /**
     * 拾取时间精度：0=精确时刻（历史数据/默认），1=只知道日期，2=上午，3=下午，4=傍晚，5=晚上
     * 模糊精度下 found_time 只代表作日期，具体时分不对外展示
     */
    private Integer foundTimePrecision;

    @TableField(typeHandler = JacksonTypeHandler.class)
    private List<String> images;

    private String claimQuestion;

    private String referenceAnswer;

    private Integer perishable;

    /** 1=贵重物品，实物进点位储物柜保管，认领通过后凭取件码开柜 */
    private Integer isValuable;

    /** 储物柜编号（站点现场柜号，如 A-03）；贵重物品才有 */
    private String lockerNo;

    private Integer itemStatus;

    private Long founderId;

    private Long actualFounderId;

    private Long dropPointId;

    private Long forwardedNoticeId;

    private Long forwarderId;

    private LocalDateTime publishedAt;

    private LocalDateTime claimedAt;

    private Integer expireWarningSent;

    /** 被判为「丢失待查」的时间：进丢失管理的起点 */
    private LocalDateTime lostAt;

    /** 找回时间：非空即「已找回」，与物品当前状态无关（可能已重新公开或又被领取） */
    private LocalDateTime lostRecoveredAt;

    /** 失主已取走时间：找回之后的最后一步，线下签字交付才算结束 */
    private LocalDateTime takenAt;

    /** 取走登记经办人（点位负责人或系统管理员） */
    private Long takenBy;

    /** 判丢满 3 天催办时间：非空表示已提醒过站点，不重复打扰 */
    private LocalDateTime lostRemindAt;

    /** 转入「待归还」的时间：14 天提醒、30 天作废都按这个时间起算 */
    private LocalDateTime returningAt;

    /** 待归还满 14 天的催办时间：非空表示已催过点位，不重复打扰 */
    private LocalDateTime returningRemindAt;

    /** 系统自动归档时间（满 30 天 / 取走后 7 天） */
    private LocalDateTime autoArchivedAt;

    private String takedownReason;

    private LocalDateTime takedownAt;

    private Long takedownBy;

    private Integer appealStatus;

    private String appealReason;

    private LocalDateTime appealAt;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
