package com.school.lostfound.vo;

import lombok.Data;

import java.util.Map;

@Data
public class DashboardVO {
    private Long totalItems;
    private Long publicItems;
    private Long pickedUpItems;
    private Long totalUsers;
    private Long totalClaims;
    private Long successClaims;
    /** 待审核认领申请数（applyStatus=0） */
    private Long pendingClaims;
    /** 待处理工单数（未处理 + 处理中） */
    private Long pendingDisputes;
    private Map<String, Long> itemsByCategory;
    private Map<String, Long> claimsByDay;
}
