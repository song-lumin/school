# -*- coding: utf-8 -*-
"""详情页贵重标记样式"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ItemDetailView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """.perish-chip { padding: 5px 11px; background: #f6e3d8; color: #a04b32; font-size: 12px; font-weight: 550; }
"""
new = """.perish-chip { padding: 5px 11px; background: #f6e3d8; color: #a04b32; font-size: 12px; font-weight: 550; }
.valuable-chip { padding: 5px 11px; background: #e7eefb; color: #2f5b96; font-size: 12px; font-weight: 550; }
"""
assert t.count(old) == 1
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('valuable chip style ok')
