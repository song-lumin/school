# -*- coding: utf-8 -*-
"""去掉重复的 reviewedByAdmin 声明"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\types\index.ts"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

dup = """  /** 1 = 管理员代审（审核人不是发布人） */
  reviewedByAdmin?: number | null
  /** 1 = 管理员代审（审核人不是发布人） */
  reviewedByAdmin?: number | null
"""
single = """  /** 1 = 管理员代审（审核人不是发布人） */
  reviewedByAdmin?: number | null
"""
assert t.count(dup) == 1
t = t.replace(dup, single)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('dedup ok')
