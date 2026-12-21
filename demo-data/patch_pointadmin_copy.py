# -*- coding: utf-8 -*-
"""站点核验弹窗：损坏件去向写清「不收回」，避免只显示「不动」"""
import io

P = r'D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue'
s = io.open(P, encoding='utf-8').read()

old = '<div>物品去向：{{ DISPOSE_LABELS[selectedVerdict.dispose] || selectedVerdict.dispose }}</div>'
new = ('<div>物品去向：{{ selectedVerdict.dispose === \'NONE\' && String(selectedVerdict.value).indexOf(\'DAMAGE\') === 0 '
       '? \'不收回（物品留在认领人，认领完成、不再重新公开）\' : (DISPOSE_LABELS[selectedVerdict.dispose] || selectedVerdict.dispose) }}</div>')
assert old in s
s = s.replace(old, new, 1)
print('OK 弹窗去向文案')

old2 = '确认「${row.item.title}」实物已收回站点？普通误领件收回后会重新公开待认领；若本单已定责为「物品损坏」，收回后直接作废归档，不会再进入公开池。'
new2 = '确认「${row.item.title}」实物已收回站点？普通误领件收回后会重新公开待认领；历史遗留的损坏待归还件收回后直接作废归档，不会再进入公开池。'
assert old2 in s
s = s.replace(old2, new2, 1)
print('OK 归还确认文案')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
