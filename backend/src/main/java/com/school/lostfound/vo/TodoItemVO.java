package com.school.lostfound.vo;

import lombok.Data;

/**
 * 管理员工作台的一张待办卡：一个数字 + 一句「下一步」，点一下直达对应页签。
 * 只做聚合展示，不承担任何业务判断 —— 真正的口径仍由各业务服务负责。
 */
@Data
public class TodoItemVO {

    /** 待办标识：CLAIM_REVIEW / DISPUTE_EXEC / DISPUTE_WAIT_POINT / REPORT / LOST_CLOSE / RETURNING / CUSTODY / CAMERA */
    private String key;

    /** 卡片标题，例：「工单待我处置积分」 */
    private String label;

    /** 一句话说明「这一步该谁做、超时了会怎样」 */
    private String desc;

    /** 待处理总数 */
    private Long count;

    /** 其中已经超时的数量（0 表示都还在时限内） */
    private Long overdue;

    /** 超时口径说明，例：「超过 24 小时」 */
    private String overdueLabel;

    /** 点击后跳转的页签 name；为空表示没有可跳转的页面 */
    private String tab;

    /** 跳转后预设的状态筛选值 */
    private Integer status;

    /** 跳转后预设的子筛选，例：丢失管理 lostState=pending */
    private String extra;

    /** 卡片按钮类型：jump=跳到对应页签，remind=只发一次催办，none=只能线下跟进 */
    private String action;

    /** action=remind 时传给 /admin/remind-pending 的类型：CLAIM / DISPUTE */
    private String remindType;
}