package com.school.lostfound.service;

import com.baomidou.mybatisplus.core.metadata.IPage;
import com.school.lostfound.dto.ClaimApplyRequest;
import com.school.lostfound.dto.ClaimRejectRequest;
import com.school.lostfound.dto.ClaimApplyRequest;
import com.school.lostfound.vo.ClaimApplyVO;

public interface ClaimService {
    ClaimApplyVO apply(ClaimApplyRequest request, Long currentUserId);

    ClaimApplyVO applyForward(ClaimApplyRequest request, Long sourceNoticeId, Long currentUserId);

    IPage<ClaimApplyVO> listByItem(Long itemId, Long currentUserId, int page, int size);

    ClaimApplyVO getById(Long id, Long currentUserId);

    void approve(Long id, Long currentUserId);

    void reject(Long id, ClaimRejectRequest request, Long currentUserId);

    ClaimApplyVO pickup(Long id, String pickupPhoto, String pickupSignature, Long currentUserId);

    void cancelPickup(Long id, Long currentUserId);

    /**
     * 释放超期未取件：通过后 days 天没人到站，申请作废、物品重新公开，不扣分。
     * 否则一件物品会被一条待取件申请永久占住，别人再也认领不了。
     */
    int releaseStalePickups(int days);

    /**
     * 兜底对账：物品已经作废/归档/超期，或者待取件的物品已经转给别人，
     * 这些认领单永远不会再有结果 —— 统一置为已拒绝并通知本人（不扣分）。
     */
    int reconcileClosedItemApplies();

    IPage<ClaimApplyVO> listMy(Long currentUserId, int page, int size);

    IPage<ClaimApplyVO> listForReview(Long currentUserId, Integer status, int page, int size);

    /** 每日清理残留的锁定申请：按物品状态与驳回次数各归各位，返回处理的申请条数 */
    int releaseStaleLocks();

    /**
     * 审核时限催办：待审申请超过 24 小时，第一次提醒点位负责人，之后升级提醒系统管理员。
     * 单笔最多催 3 次，避免刷屏；返回本次催办的申请条数。
     */
    int escalatePendingReviews();
}
