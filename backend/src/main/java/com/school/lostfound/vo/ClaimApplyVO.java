package com.school.lostfound.vo;

import com.school.lostfound.entity.ClaimApply;
import lombok.Data;
import org.springframework.beans.BeanUtils;

import java.time.LocalDateTime;

@Data
public class ClaimApplyVO {
    private Long id;
    private Long itemId;
    private Long sourceNoticeId;
    private String itemTitle;
    private String claimQuestion;
    /** 物品所在投放点及其负责人联系方式，供认领人到站前咨询 */
    private Long dropPointId;
    private String dropPointName;
    private String dropPointLocation;
    private String dropPointAdminName;
    private String dropPointAdminPhone;
    private Long claimerId;
    private String claimerName;
    private String answer;
    private Integer applyStatus;
    private String rejectReason;
    private Integer rejectCount;
    private Integer confidenceScore;
    private Integer lowConfidence;
    private String confidenceReason;
    /** AI = 模型判读；RULE = 规则算法估分。前端据此打一个来源标签 */
    private String confidenceSource;
    private LocalDateTime pickupTime;
    private String pickupPhoto;
    private String pickupSignature;
    private LocalDateTime createdAt;
    /** 物品自身状态：8=丢失；找到后带找回时间，便于失主在「我的认领」直接看到 */
    private Integer itemStatus;
    private LocalDateTime itemLostAt;
    private LocalDateTime itemLostRecoveredAt;
    /** 贵重物品取件码：仅审核通过后下发给本人 */
    private String pickupCode;
    private String lockerNo;
    private Integer isValuable;
    /** 1=管理员代审 */
    private Integer reviewedByAdmin;

    public static ClaimApplyVO fromEntity(ClaimApply apply, String itemTitle, String claimQuestion, String claimerName) {
        ClaimApplyVO vo = new ClaimApplyVO();
        BeanUtils.copyProperties(apply, vo);
        vo.setItemTitle(itemTitle);
        vo.setClaimQuestion(claimQuestion);
        vo.setClaimerName(claimerName);
        return vo;
    }
}
