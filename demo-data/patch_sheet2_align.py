# -*- coding: utf-8 -*-
"""按 Sheet2 口径修正：①从未投放只退投放 1 分；②损坏件走「待归还→入库作废」"""
import io

BP = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(BP, encoding='utf-8').read()


def rep(old, new, msg):
    global s
    assert old in s, 'anchor missing: ' + msg
    s = s.replace(old, new, 1)
    print('OK ' + msg)


# ① 损坏件恢复「待归还」去向（收回动作留给站点，入库时再作废）
rep('''        // 损坏件：实物由站点线下收回，但收回后只能作废归档，绝不回公开池（否则下一个人领到还是坏的）
        if (TYPE_ITEM_DAMAGED.equals(type)) {
            return "VOIDED";
        }
        // 误领 / 冒领：本次成交无效，物品收回后重新公开，让真失主继续认领
        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type)) {
            return "RETURNING";
        }''',
    '''        // 误领 / 冒领 / 损坏：一律先「待归还」等站点线下收实物；
        // 损坏件在入库那一步按结算类型强制作废（见 returnIn），保证收回后不回公开池
        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type) || TYPE_ITEM_DAMAGED.equals(type)) {
            return "RETURNING";
        }''',
    'damage dispose back to returning')

# ② 从未投放：只退投放 1 分，转发与 3 分都因未成交而无需处理
rep('''            return VERDICT_NF_NOT_DELIVERED.equals(verdict) ? List.of("PUBLISH_PICKUP", "FORWARD") : List.of();''',
    '''            // 未成交：3 分与转发分都没发过，只需退回站点确认投放时发的 +1
            return VERDICT_NF_NOT_DELIVERED.equals(verdict) ? List.of("PUBLISH_CHECK") : List.of();''',
    'not delivered suggest items')

rep('''        // 发放按成交绑定了 applyId，这里按同一笔申请回滚
        rollbackSingle(publisherId, "PICKUP_ISSUE", 3, item.getId(), apply.getId(), reason, operatorId);
        // 投放/交物的 +1 保留：图2 该行只要求回滚拾获的 3 分并扣 2 分
        rollbackForwardReward(item, apply, reason, operatorId);''',
    '''        // 未确认领取就没有成交：+3 与转发 +1 从未发放，无从回滚；
        // 按图2 只退回「站点确认投放时发的 +1」，并扣发布人 2 分
        rollbackSingle(publisherId, "CHECK_ISSUE", 1, item.getId(), null, reason, operatorId);''',
    'not delivered rollback target')

io.open(BP, 'w', encoding='utf-8', newline='').write(s)
print('dispute service patched')

# ③ returnIn：损坏案即使 dispose 是 RETURNING，也按纠纷类型强制作废
RP = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java'
r = io.open(RP, encoding='utf-8').read()

old = '''        String disposed = latestVerdict == null ? null : latestVerdict.getSiteDispose();
        boolean damagedVerdict = "VOIDED".equalsIgnoreCase(disposed)
                || (disposed == null && disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()'''
new = '''        String disposed = latestVerdict == null ? null : latestVerdict.getSiteDispose();
        // 损坏案的结论去向写的是「待归还」（等站点把实物收回来），但入库这一秒必须作废：
        // 只看 site_dispose 会把 RETURNING 当成「重新公开」，把坏件又扔回公开池
        boolean damagedDispute = latestVerdict != null
                && DISPUTE_TYPE_ITEM_DAMAGED.equals(latestVerdict.getDisputeType());
        boolean damagedVerdict = damagedDispute
                || "VOIDED".equalsIgnoreCase(disposed)
                || (disposed == null && disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()'''
assert old in r
r = r.replace(old, new, 1)
io.open(RP, 'w', encoding='utf-8', newline='').write(r)
print('returnIn patched')
