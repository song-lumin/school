# -*- coding: utf-8 -*-
import io, re

P = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java'
s = io.open(P, encoding='utf-8').read()

old = '''        // 损坏件绝不重回公开池：该物品只要存在「物品损坏」定责通过的记录，入库即作废归档
        boolean damagedVerdict = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .eq(Dispute::getDisputeType, DISPUTE_TYPE_ITEM_DAMAGED)
                .eq(Dispute::getStatus, DISPUTE_STATUS_APPROVED)) > 0;'''

new = '''        // 优先读定责时落库的处置结论：站点给结论、系统执行后写进 site_dispose，
        // 不再靠「有没有 ITEM_DAMAGED 工单」反查，避免站点处置与工单类型两套口径打架
        Dispute latestVerdict = disputeMapper.selectOne(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .in(Dispute::getStatus, DISPUTE_STATUS_APPROVED, DISPUTE_STATUS_CREDIT_PENDING)
                .orderByDesc(Dispute::getId)
                .last("LIMIT 1"));
        String disposed = latestVerdict == null ? null : latestVerdict.getSiteDispose();
        boolean damagedVerdict = "VOIDED".equalsIgnoreCase(disposed)
                || (disposed == null && disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .eq(Dispute::getDisputeType, DISPUTE_TYPE_ITEM_DAMAGED)
                .eq(Dispute::getStatus, DISPUTE_STATUS_APPROVED)) > 0);'''

if 'latestVerdict' not in s:
    assert old in s, 'returnIn 锚点不存在'
    s = s.replace(old, new, 1)
    print('returnIn replace ok')
else:
    print('returnIn already patched')

if 'DISPUTE_STATUS_CREDIT_PENDING' not in s:
    m = re.search(r'(?m)^([ \t]*)private static final int DISPUTE_STATUS_APPROVED = 1;[ \t]*$', s)
    assert m, 'DISPUTE_STATUS_APPROVED 行未找到'
    indent = m.group(1)
    s = s[:m.end()] + '\n' + indent + 'private static final int DISPUTE_STATUS_CREDIT_PENDING = 4;' + s[m.end():]
    print('constant inserted')
else:
    print('constant already exists')

assert 'DISPUTE_STATUS_CREDIT_PENDING' in s
assert 'latestVerdict' in s
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('done')
