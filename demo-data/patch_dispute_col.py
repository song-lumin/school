# -*- coding: utf-8 -*-
"""申诉工单状态列加宽，避免「处理中（等站点出结论）」被裁"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = '''            <el-table-column label="状态" width="118">'''
assert t.count(old) == 1
t = t.replace(old, '''            <el-table-column label="状态" width="168">''')

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('col widened')
