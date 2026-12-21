# -*- coding: utf-8 -*-
"""柜号只对能看见点位的人下发；审核通过时生成取件码并写进取件通知；认领 VO 带出取件码"""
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


# A. 看不到点位 → 也看不到柜号
patch(BE + r"\service\impl\FoundItemServiceImpl.java", [(
    """                    if (!canSeePoint) {
                        vo.setDropPointName(null);
                        vo.setDropPointId(null);
                        vo.setPointLocked(true);
                        return vo;
                    }
""",
    """                    if (!canSeePoint) {
                        vo.setDropPointName(null);
                        vo.setDropPointId(null);
                        // 柜号跟点位同级：知道柜号等于知道去哪找，一并藏起来
                        vo.setLockerNo(null);
                        vo.setPointLocked(true);
                        return vo;
                    }
""")], 'hide locker with point')

# B. 审核通过：生成取件码 + 通知里带上柜号与取件码
patch(BE + r"\service\impl\ClaimServiceImpl.java", [
    ("""        apply.setApplyStatus(ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
        claimApplyMapper.updateById(apply);
""",
     """        apply.setApplyStatus(ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
        // 贵重物品进储物柜：通过这一秒才发取件码，没通过的人拿不到
        boolean valuable = item.getIsValuable() != null && item.getIsValuable() == 1;
        if (valuable) {
            apply.setPickupCode(generatePickupCode());
        }
        claimApplyMapper.updateById(apply);
"""),
    ("""        content.append("到场请带本人证件，与站点当面核对物品后再签字确认，确认取件后才会发放诚信分；")
""",
     """        if (valuable) {
            if (item.getLockerNo() != null && !item.getLockerNo().isBlank()) {
                content.append("贵重物品存放在储物柜 ").append(item.getLockerNo()).append("，取件码：")
                        .append(apply.getPickupCode()).append("（仅你本人可见，到柜输入即可开柜，取件后失效）。");
            } else {
                content.append("贵重物品存放在站点储物柜，取件码：").append(apply.getPickupCode())
                        .append("（仅你本人可见，到站后由负责人带你开柜）。");
            }
        }
        content.append("到场请带本人证件，与站点当面核对物品后再签字确认，确认取件后才会发放诚信分；")
"""),
    ("""    private ClaimApply getApplyOrThrow(Long id) {
""",
     """    /** 6 位取件码：只发一次，避免可猜 */
    private String generatePickupCode() {
        return String.format("%06d", java.util.concurrent.ThreadLocalRandom.current().nextInt(1_000_000));
    }

    private ClaimApply getApplyOrThrow(Long id) {
"""),
], 'approve pickup code')

# C. 认领 VO 填充柜号与贵重标记
patch(BE + r"\service\impl\ClaimServiceImpl.java", [
    ("""                    if (item != null) {
                        vo.setItemStatus(item.getItemStatus());
                        vo.setItemLostAt(item.getLostAt());
                        vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
                    }
""",
     """                    if (item != null) {
                        vo.setItemStatus(item.getItemStatus());
                        vo.setItemLostAt(item.getLostAt());
                        vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
                        vo.setIsValuable(item.getIsValuable());
                        vo.setLockerNo(item.getLockerNo());
                    }
"""),
    ("""        if (item != null) {
            vo.setItemStatus(item.getItemStatus());
            vo.setItemLostAt(item.getLostAt());
            vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
        }
""",
     """        if (item != null) {
            vo.setItemStatus(item.getItemStatus());
            vo.setItemLostAt(item.getLostAt());
            vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
            vo.setIsValuable(item.getIsValuable());
            vo.setLockerNo(item.getLockerNo());
        }
"""),
], 'claim vo fields')
