# -*- coding: utf-8 -*-
"""设计说明同步到定稿：损坏只定责不收回；R4 待投放后公开；R11 作废重提+站内信"""
import io

DOC = r'D:\codex\codex-data\schoollose\设计说明-纠纷两段处置与积分执行.md'
s = io.open(DOC, encoding='utf-8').read()


def rep(old, new, msg):
    global s
    assert old in s, 'missing: ' + msg
    s = s.replace(old, new)
    print('OK ' + msg)


rep('| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | 待归还（站点收回后作废归档） | 认领方认领分 | — | 否 |',
    '| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | 不收回（物品留在认领人，保持已领取） | 认领方认领分 | — | 否 |',
    '损坏 CLAIMER 行')

rep('| 物品损坏 | `DAMAGE_PUBLISHER` 发布人责任 | 同上 | 无 | **扣发布人 2 分** | 否 |',
    '| 物品损坏 | `DAMAGE_PUBLISHER` 发布人责任 | 不收回（认领关系保持完成） | 无 | **扣发布人 2 分** | 否 |',
    '损坏 PUBLISHER 行')

rep('| 物品损坏 | `DAMAGE_SITE` 站点责任 | 同上 |',
    '| 物品损坏 | `DAMAGE_SITE` 站点责任 | 不收回（认领关系保持完成） |',
    '损坏 SITE 行')

rep('| 物品损坏 | `DAMAGE_MAJEURE` 不可抗力 | 同上 |',
    '| 物品损坏 | `DAMAGE_MAJEURE` 不可抗力 | 不收回（认领关系保持完成） |',
    '损坏 MAJEURE 行')

old_hard = s[s.find('1. 损坏件结论落'):]
old_hard_line = old_hard[:old_hard.find('\n')]
rep(old_hard_line,
    '1. 损坏案只定责不收回：物品已交付认领人，认领关系成立，状态保持「已领取(3)」，结论去向为 `NONE`；'
    '不进「待归还」，不退回站点，也不重新公开（历史遗留的 7 态损坏件，`returnIn` 仍按 `site_dispose` 强制作废兜底）。',
    '硬约束第 1 条')

rep('3. **损坏件不再回公开池（结论即 VOIDED），但保留发布人奖励**',
    '3. **损坏件不回公开池（物品留在认领人，状态保持已领取），并保留发布人奖励**',
    '回滚说明第 3 条')

io.open(DOC, 'w', encoding='utf-8', newline='').write(s)
print('doc synced')
