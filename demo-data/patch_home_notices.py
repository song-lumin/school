# -*- coding: utf-8 -*-
"""首页寻物启事：查进行中（status 0）而不是已找到（status 1），并多显示几条"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\HomeView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = "lostNoticeApi.list({ status: 1, page: 1, size: 4 })"
assert t.count(old) == 1
t = t.replace(old, "lostNoticeApi.list({ status: 0, page: 1, size: 5 })")

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('home notices fixed')
