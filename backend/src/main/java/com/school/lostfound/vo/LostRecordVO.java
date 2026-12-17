package com.school.lostfound.vo;

import lombok.Data;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/** 丢失档案详情：档案本身 + 物件上下文 + 认领尝试 + 处置轨迹 */
@Data
public class LostRecordVO {

    private Long id;
    private Long itemId;
    private String title;
    private String category;
    private String coverImage;
    private Integer itemStatus;
    private Long pointId;
    private String pointName;
    private String founderName;

    /** 判丢 */
    private LocalDateTime lostAt;
    private Long lostBy;
    private String lostByName;
    private String lostSource;
    private String lostSourceLabel;
    private String lostReason;

    /** 失主与联系方式 */
    private Long ownerUserId;
    private String ownerUserName;
    private String ownerRealName;
    private String ownerName;
    private String ownerPhone;
    private String contactChannel;
    private String contactChannelLabel;
    private String ownerNote;

    /** 失主自己在「我的丢失」里补的丢失经过 */
    private LocalDateTime selfLostAt;
    private String selfLostPlace;
    private String selfLostDesc;
    private LocalDateTime selfSubmittedAt;

    /** 通知 */
    private Integer notifyCount;
    private LocalDateTime firstNotifiedAt;
    private LocalDateTime lastNotifiedAt;

    /** 找回与取走 */
    private LocalDateTime recoveredAt;
    private String recoveredByName;
    private LocalDateTime takenAt;
    private String takenByName;
    private Long takerUserId;
    private String takerUserName;
    private String takerName;
    private String handoverNote;

    /** 结案 */
    private String closeType;
    private String closeTypeLabel;
    private LocalDateTime closedAt;
    private String closeNote;

    private Long disputeId;
    private Integer disputeStatus;
    private String siteVerdict;
    private Long liabilityId;
    private Integer liabilityStatus;

    private List<Attempt> claims = new ArrayList<>();
    private List<Timeline> timeline = new ArrayList<>();

    /** 这件物品上所有认领尝试（含被丢失终止的），用来判断「谁是失主」 */
    @Data
    public static class Attempt {
        private Long applyId;
        private Long claimerId;
        private String claimerName;
        private Integer applyStatus;
        private String applyStatusLabel;
        private LocalDateTime submitAt;
        private String rejectReason;
        private String aiVerdict;
        private Integer confidenceScore;
        private Boolean creditIssued;
    }

    /** 处置轨迹：按时间排序的「谁在什么时候做了什么」 */
    @Data
    public static class Timeline {
        private LocalDateTime at;
        private String label;
        private String detail;

        public Timeline() {
        }

        public Timeline(LocalDateTime at, String label, String detail) {
            this.at = at;
            this.label = label;
            this.detail = detail;
        }
    }
}