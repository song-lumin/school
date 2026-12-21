# -*- coding: utf-8 -*-
"""流程图同步三条定稿"""
import io

P = r'D:\codex\codex-data\schoollose\流程图-按角色泳道长图.html'
s = io.open(P, encoding='utf-8').read()


def rep(old, new, msg):
    global s
    assert old in s, 'missing: ' + msg
    s = s.replace(old, new)
    print('OK ' + msg)


rep('物品转「待归还」；此前被锁的其他申请自动解锁，真正失主可继续认领',
    '物品转「待归还」；其余排队锁定申请一律作废（逐条站内信，需重新提交），答错满 3 次者保持锁定',
    '阶段8 锁定口径')

rep('不重判事实，只执行/调整/打回；损坏件一律作废归档，绝不回公开池',
    '不重判事实，只执行/调整/打回；损坏件不收回 —— 物品留在认领人，状态保持「已领取」，只按责任方回滚与扣分',
    '阶段12 损坏去向')

io.open(P, 'w', encoding='utf-8', newline='').write(s)

# 结构自检：stage / cell 数量与 div 平衡
print('stage=%d cell=%d header=%d' % (s.count('class="stage"'), s.count('class="cell'),
                                     s.count('class="header')))
print('div open=%d close=%d' % (s.count('<div'), s.count('</div>')))
