# -*- coding: utf-8 -*-
"""管理员代审：记标记、审核前先提醒发布人、代审单不发认领积分"""
import io

BE = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"


def load(p):
    raw = io.open(p, encoding='utf-8', newline='').read()
    return raw.replace('\r\n', '\n'), ('\r\n' in raw)


def save(p, t, crlf):
    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


def patch(path, pairs, label):
    t, crlf = load(path)
    for old, new in pairs:
        assert t.count(old) == 1, (label, t.count(old), old[:60])
        t = t.replace(old, new)
    save(path, t, crlf)
    print(label, 'ok')


# 实体
patch(BE + r"\entity\ClaimApply.java", [(
    """    private String pickupCode;
""",
    """    private String pickupCode;

    /** 1=由管理员代审（审核人不是发布人）：先提醒发布人，本单不发认领积分 */
    private Integer reviewedByAdmin;
""")], 'ClaimApply entity')

# VO
patch(BE + r"\vo\ClaimApplyVO.java", [(
    """    private Integer isValuable;
""",
    """    private Integer isValuable;
    /** 1=管理员代审 */
    private Integer reviewedByAdmin;
""")], 'ClaimApplyVO')

# 审核：代审判定 + 先提醒 + 通知文案
patch(BE + r"\service\impl\ClaimServiceImpl.java", [
    ("""        apply.setApplyStatus(ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
        // 贵重物品进储物柜：通过这一秒才发取件码，没通过的人拿不到
        boolean valuable = item.getIsValuable() != null && item.getIsValuable() == 1;
""",
     """        // 代审：审核人不是发布人（系统管理员/点位管理员帮忙审）。
        // 规矩是先提醒发布人一声，再落通过；代审单不结算认领积分，避免「帮忙审核」变成刷分口子。
        User reviewer = userMapper.selectById(currentUserId);
        boolean proxyReview = !item.getFounderId().equals(currentUserId);
        apply.setReviewedByAdmin(proxyReview ? 1 : 0);
        if (proxyReview) {
            String reviewerName = reviewer == null ? "管理员"
                    : (reviewer.getRealName() != null && !reviewer.getRealName().isBlank()
                    ? reviewer.getRealName() : reviewer.getUsername());
            User claimerUser = userMapper.selectById(apply.getClaimerId());
            String claimerName = claimerUser == null ? "有同学"
                    : (claimerUser.getRealName() != null && !claimerUser.getRealName().isBlank()
                    ? claimerUser.getRealName() : claimerUser.getUsername());
            messageService.push(item.getFounderId(), "管理员代为审核 · 你发布的物品",
                    "管理员 " + reviewerName + " 正在代你审核「" + item.getTitle() + "」的认领申请（申请人："
                            + claimerName + "）。代审不影响你的拾获奖励（取件完成仍发 +3），"
                            + "但这笔认领的「认领 +1」不再发放。如你知道该申请人不对，请尽快联系站点拦截。",
                    "CLAIM", item.getId(), apply.getId());
            if (item.getDropPointId() != null) {
                DropPoint proxyPoint = dropPointMapper.selectById(item.getDropPointId());
                if (proxyPoint != null && proxyPoint.getAdminId() != null
                        && !proxyPoint.getAdminId().equals(currentUserId)) {
                    messageService.push(proxyPoint.getAdminId(), "管理员代为审核 · 需你现场把关",
                            "管理员 " + reviewerName + " 代发布人通过了「" + item.getTitle() + "」的认领申请（申请人："
                                    + claimerName + "）。请到站时核对证件与物品特征，确认无误再交付签字。",
                            "CLAIM", item.getId(), apply.getId());
                }
            }
        }

        apply.setApplyStatus(ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
        // 贵重物品进储物柜：通过这一秒才发取件码，没通过的人拿不到
        boolean valuable = item.getIsValuable() != null && item.getIsValuable() == 1;
"""),
    ("""        content.append("到场请带本人证件，与站点当面核对物品后再签字确认，确认取件后才会发放诚信分；")
""",
     """        if (proxyReview) {
            content.append("本单由管理员代为审核，取件完成后不再发放认领积分。");
        }
        content.append("到场请带本人证件，与站点当面核对物品后再签字确认，确认取件后才会发放诚信分；")
"""),
    ("""        if (!creditService.hasLivePickupReward(publisherId, item.getId())) {
            creditService.issueCreditOnce(publisherId, PICKUP_ISSUE_CREDIT, "PICKUP_ISSUE",
                    item.getId(), apply.getId(), "失主取件完成（拾获者）", currentUserId);
        }
        creditService.issueCreditOnce(apply.getClaimerId(), CLAIMANT_CREDIT, "PICKUP_ISSUE",
                item.getId(), apply.getId(), "失主取件完成（认领者）", currentUserId);
""",
     """        if (!creditService.hasLivePickupReward(publisherId, item.getId())) {
            creditService.issueCreditOnce(publisherId, PICKUP_ISSUE_CREDIT, "PICKUP_ISSUE",
                    item.getId(), apply.getId(), "失主取件完成（拾获者）", currentUserId);
        }
        // 代审单只结算拾获方，认领 +1 不发：审核不是发布人做的，这一分不跟着走
        boolean proxyReviewed = apply.getReviewedByAdmin() != null && apply.getReviewedByAdmin() == 1;
        if (!proxyReviewed) {
            creditService.issueCreditOnce(apply.getClaimerId(), CLAIMANT_CREDIT, "PICKUP_ISSUE",
                    item.getId(), apply.getId(), "失主取件完成（认领者）", currentUserId);
        }
"""),
], 'approve proxy review')
