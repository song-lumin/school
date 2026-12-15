# -*- coding: utf-8 -*-
"""按定稿改三处：R16 损坏保持认领完成；R11 作废排队申请补站内信"""
import io

DP = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(DP, encoding='utf-8').read()


def rep(old, new, msg, f=None):
    global s
    assert old in s, 'anchor missing: ' + msg
    s = s.replace(old, new, 1)
    print('OK ' + msg)


# 1) 损坏案不动物品状态
rep('''        // 误领 / 冒领 / 损坏：一律先「待归还」等站点线下收实物；
        // 损坏件在入库那一步按结算类型强制作废（见 returnIn），保证收回后不回公开池
        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type) || TYPE_ITEM_DAMAGED.equals(type)) {
            return "RETURNING";
        }''',
    '''        // 误领 / 冒领：本次成交无效，物品先「待归还」等站点收回，入库后重新公开
        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type)) {
            return "RETURNING";
        }
        // 损坏：物品已经交付到认领人手里、认领关系成立，只定责不收回，状态保持「已领取」
        if (TYPE_ITEM_DAMAGED.equals(type)) {
            return "NONE";
        }''',
    'damage dispose none')

rep('''            // 损坏件按规则表「转发不动」，这里不撤回转发奖励
            item.setItemStatus(ItemStatus.RETURNING.getCode());
            foundItemMapper.updateById(item);
            notifyPublisherInvalidated(item, dispute.getId(), label,
                    "认领人反馈领取后物品已损坏，该次认领已作废，物品退回站点核验。" + faultText,
                    "该情形不计误领次数（除认定认领人担责外）。", false, false);
            notifyClaimerInvalidated(apply, item, dispute.getId(), label,
                    "你反馈的「物品损坏」已核实，本次认领已作废、物品退回站点。",
                    faultText, claimerCreditLine, false);''',
    '''            // 损坏件「转发不动」，这里不撤回转发奖励；
            // 物品已交付认领人，认领关系仍然成立，状态保持「已领取」，不退回站点、不重新公开
            notifyPublisherInvalidated(item, dispute.getId(), label,
                    "认领人反馈领取后物品已损坏，经核验：" + faultText
                            + "物品仍在认领人处，状态保持「已领取（认领完成）」，不退回站点、也不会重新公开。",
                    "该情形不计误领次数（除认定认领人担责外）。", false, false);
            notifyClaimerInvalidated(apply, item, dispute.getId(), label,
                    "你反馈的「物品损坏」已核实：物品已在你处，本次认领视为完成，仅按责任方处理积分，不需要你把东西送回站点。",
                    faultText, claimerCreditLine, false);''',
    'damage keep picked up')

io.open(DP, 'w', encoding='utf-8', newline='').write(s)
print('dispute service patched')

# 2) 排队作废补站内信
CP = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java'
c = io.open(CP, encoding='utf-8').read()

old_cancel = '''            ClaimApply voidUpdate = new ClaimApply();
            voidUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
            voidUpdate.setRejectReason("原认领人现场取消，物品已重新公开；本次申请作废，如需认领请重新提交");
            claimApplyMapper.update(voidUpdate, voidWrapper);
        }'''
new_cancel = '''            ClaimApply voidUpdate = new ClaimApply();
            voidUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
            voidUpdate.setRejectReason("原认领人现场取消，物品已重新公开；本次申请作废，如需认领请重新提交");
            claimApplyMapper.update(voidUpdate, voidWrapper);

            // 每个被作废的排队人都要单独收到通知，否则他只看到「锁定中」突然消失
            for (ClaimApply voided : voidedApplies) {
                messageService.push(voided.getClaimerId(), "你的认领申请已作废 · 物品重新公开",
                        "「" + item.getTitle() + "」的原认领人现场取消，物品已重新回到「公开待认领」。"
                                + "你此前的排队申请已作废（不记驳回次数、不扣诚信分），如需认领请重新提交。",
                        "CLAIM", item.getId(), voided.getId());
            }
        }'''
assert old_cancel in c
c = c.replace(old_cancel, new_cancel, 1)
print('OK cancelPickup notify')

old_pick = '''        LambdaQueryWrapper<ClaimApply> lockedWrapper = new LambdaQueryWrapper<>();
        lockedWrapper.eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.LOCKED.getCode());
        ClaimApply lockedUpdate = new ClaimApply();
        lockedUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
        claimApplyMapper.update(lockedUpdate, lockedWrapper);'''
new_pick = '''        LambdaQueryWrapper<ClaimApply> lockedWrapper = new LambdaQueryWrapper<>();
        lockedWrapper.eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.LOCKED.getCode());
        List<ClaimApply> lockedBeforePickup = claimApplyMapper.selectList(lockedWrapper);
        ClaimApply lockedUpdate = new ClaimApply();
        lockedUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
        claimApplyMapper.update(lockedUpdate, lockedWrapper);

        // 取件成功即结束排队：每个被作废的人都收到通知，避免申请无声消失
        for (ClaimApply lockedApply : lockedBeforePickup) {
            messageService.push(lockedApply.getClaimerId(), "本次认领申请已作废 · 物品已交付他人",
                    "「" + item.getTitle() + "」已按核对通过的那笔申请完成交付，你此前的排队申请随之作废"
                            + "（不记驳回次数、不扣诚信分）。如该物品后续重新公开，可再次提交认领。",
                    "CLAIM", item.getId(), lockedApply.getId());
        }'''
assert old_pick in c
c = c.replace(old_pick, new_pick, 1)
print('OK pickup notify')

io.open(CP, 'w', encoding='utf-8', newline='').write(c)

# 3) 前端损坏四项去向改 NONE
TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()
for key in ["{ value: 'DAMAGE_CLAIMER',", "{ value: 'DAMAGE_PUBLISHER',", "{ value: 'DAMAGE_SITE',", "{ value: 'DAMAGE_MAJEURE',"]:
    i = t.find(key)
    assert i > 0, key
    e = t.find('\n', i)
    seg = t[i:e]
    assert "dispose: 'RETURNING'" in seg, seg
    t = t[:i] + seg.replace("dispose: 'RETURNING'", "dispose: 'NONE'") + t[e:]
print('frontend damage dispose -> NONE')
io.open(TP, 'w', encoding='utf-8', newline='').write(t)
