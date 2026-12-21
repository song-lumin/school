package com.school.lostfound.service;

import com.baomidou.mybatisplus.core.metadata.IPage;
import com.school.lostfound.entity.User;
import com.school.lostfound.vo.DashboardVO;
import com.school.lostfound.vo.ExpireWarningVO;
import com.school.lostfound.vo.UserVO;

import java.util.List;
import java.util.Map;

public interface AdminService {
    IPage<UserVO> listUsers(String keyword, String role, Integer status, int page, int size);

    void updateUserRole(Long userId, String role);

    void updateUserStatus(Long userId, Integer status);

    DashboardVO getDashboard();

    /**
     * 一键提醒待办责任方：CLAIM=提醒物品发布人审认领，DISPUTE=提醒点位负责人处理工单。
     * @return 实际收到提醒的人数
     */
    int remindPending(String type);

    /** 单件物品认领催办：只提醒该物品的发布人，返回提醒人数（0 或 1） */
    int remindItemClaims(Long itemId);

    List<ExpireWarningVO> getExpireWarnings();

    void rollbackCredit(Map<String, Object> request, Long operatorId);

    void adjustCredit(Long userId, Integer newScore, String reason, Long operatorId);

    java.util.List<com.school.lostfound.entity.CreditLog> userCreditLogs(Long userId);
}
