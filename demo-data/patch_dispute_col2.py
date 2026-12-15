# -*- coding: utf-8 -*-
"""状态列 168 -> 184"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
old = '<el-table-column label="状态" width="168">'
assert t.count(old) == 1
t = t.replace(old, '<el-table-column label="状态" width="184">')
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('184 ok')
