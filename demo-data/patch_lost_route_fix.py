# -*- coding: utf-8 -*-
"""从点位页跳过来：丢失类工单不弹积分弹窗，直接定位到「确认丢失 · 结案」"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """      const row = adminDisputes.value.find((d: any) => String(d.id) === target)
      if (row && row.status === 4) openDisputeCredit(row as any)"""
new = """      const row = adminDisputes.value.find((d: any) => String(d.id) === target)
      // 丢失类不走积分处置：留在列表里点「确认丢失 · 结案」，避免又弹一个「无需回滚」的积分框
      if (row && row.status === 4 && row.siteDispose !== 'LOST') openDisputeCredit(row as any)"""
assert t.count(old) == 1
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
