# -*- coding: utf-8 -*-
"""AdminView 补 .stat-sub 样式"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
norm = raw.replace('\r\n', '\n')

old = '''.stat-label {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}'''
new = '''.stat-label {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.stat-sub {
  color: #b3bcb7;
  font-size: 11px;
  line-height: 1.4;
  margin-top: 2px;
}'''
assert norm.count(old) == 1
norm = norm.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(norm.replace('\n', '\r\n') if crlf else norm)
print('OK stats-sub style')
