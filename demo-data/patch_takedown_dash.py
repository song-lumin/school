# -*- coding: utf-8 -*-
"""被下架页操作列：去掉审核中时的破折号，避免和「修改重提」挤在一起"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\FeedbackView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = '''                link type="primary" @click="openAppealDialog(row)">申诉</el-button>
              <span v-else style="color: #909399">—</span>'''
new = '''                link type="primary" @click="openAppealDialog(row)">申诉</el-button>'''
assert t.count(old) == 1
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('ok')
