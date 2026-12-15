# -*- coding: utf-8 -*-
"""未找回 = 状态 8 且没有找回时间"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

pairs = [
    ("""  if (lostState.value === 'pending') return allLost.value.filter((r: any) => r.itemStatus === 8)""",
     """  if (lostState.value === 'pending') {
    return allLost.value.filter((r: any) => r.itemStatus === 8 && !r.lostRecoveredAt)
  }"""),
    ("""      pending: allLost.value.filter((r: any) => r.itemStatus === 8).length,""",
     """      pending: allLost.value.filter((r: any) => r.itemStatus === 8 && !r.lostRecoveredAt).length,"""),
]
for old, new in pairs:
    assert t.count(old) == 1, old[:40]
    t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
