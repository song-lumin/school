package com.school.lostfound.vo;

import lombok.Data;

import java.util.List;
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
    /** 工作台待办聚合：每张卡对应一类需要系统管理员动手的事 */
    private List<TodoItemVO> todos;
}
