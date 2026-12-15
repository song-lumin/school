# -*- coding: utf-8 -*-
"""删掉丢失管理页签顶部那段说明文字"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = '''            <span class="lost-tip">
              站点把工单判成「丢失待查」后，物品进这里收尾：未找回可以标「已找回」（线下交还，不重开线上认领）或「确认丢失」（归档结束）。这里只改状态，不产生新的认领流程。
            </span>
'''
assert t.count(old) == 1
t = t.replace(old, '')

old2 = '.lost-tip { font-size: 12.5px; color: #7a8a81; line-height: 1.6; flex: 1 1 420px; }\n'
assert t.count(old2) == 1
t = t.replace(old2, '')

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('removed lost-tip')
