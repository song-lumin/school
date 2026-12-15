# -*- coding: utf-8 -*-
"""贵重物品储物柜 + 取件码：后端字段、发布入库、审核通过生成取件码并写进通知"""
import io

ROOT = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"


def load(p):
    raw = io.open(p, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf


def save(p, t, crlf):
    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


def patch(path, pairs, label):
    t, crlf = load(path)
    for old, new in pairs:
        assert t.count(old) == 1, (label, t.count(old), old[:60])
        t = t.replace(old, new)
    save(path, t, crlf)
    print(label, 'ok')


# 1) 实体：found_item 加 is_valuable / locker_no
patch(ROOT + r"\entity\FoundItem.java", [(
    """    private Integer perishable;
""",
    """    private Integer perishable;

    /** 1=贵重物品，实物进点位储物柜保管，认领通过后凭取件码开柜 */
    private Integer isValuable;

    /** 储物柜编号（站点现场柜号，如 A-03）；贵重物品才有 */
    private String lockerNo;
""")], 'FoundItem entity')

# 2) 实体：claim_apply 加 pickup_code
patch(ROOT + r"\entity\ClaimApply.java", [(
    """    private Integer applyStatus;
""",
    """    private Integer applyStatus;

    /** 贵重物品取件码：审核通过时生成，仅认领人可见；取件后失效 */
    private String pickupCode;
""")], 'ClaimApply entity')

# 3) 发布请求
patch(ROOT + r"\dto\FoundItemRequest.java", [(
    """    private Integer perishable;
""",
    """    private Integer perishable;

    /** 1=贵重物品（进储物柜保管） */
    private Integer isValuable;

    /** 储物柜编号（贵重物品填写，≤20 字） */
    @Size(max = 20, message = "储物柜编号最多 20 字")
    private String lockerNo;
""")], 'FoundItemRequest')

# 4) 发布入库
patch(ROOT + r"\service\impl\FoundItemServiceImpl.java", [(
    """        item.setPerishable(request.getPerishable() != null ? request.getPerishable() : 0);
""",
    """        item.setPerishable(request.getPerishable() != null ? request.getPerishable() : 0);
        // 贵重物品：实物放站点储物柜，审核通过后给认领人发取件码开柜
        boolean valuable = request.getIsValuable() != null && request.getIsValuable() == 1;
        item.setIsValuable(valuable ? 1 : 0);
        String lockerNo = request.getLockerNo() == null ? null : request.getLockerNo().trim();
        item.setLockerNo(valuable && lockerNo != null && !lockerNo.isEmpty() ? lockerNo : null);
""")], 'publish save')

# 5) 物品 VO：贵重标记；柜号只对能看见点位的人下发
patch(ROOT + r"\vo\FoundItemVO.java", [(
    """    private Integer perishable;
""",
    """    private Integer perishable;
    /** 1=贵重物品（储物柜保管） */
    private Integer isValuable;
    /** 储物柜编号：仅能看见点位的人可见 */
    private String lockerNo;
""")], 'FoundItemVO')

# 6) 认领 VO：取件码 + 柜号 + 贵重标记
patch(ROOT + r"\vo\ClaimApplyVO.java", [(
    """    private LocalDateTime itemLostRecoveredAt;
""",
    """    private LocalDateTime itemLostRecoveredAt;
    /** 贵重物品取件码：仅审核通过后下发给本人 */
    private String pickupCode;
    private String lockerNo;
    private Integer isValuable;
""")], 'ClaimApplyVO')
