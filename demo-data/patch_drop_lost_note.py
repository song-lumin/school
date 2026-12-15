# -*- coding: utf-8 -*-
"""删掉点位工作台统计区下方「另有 N 件丢失待查…等你收尾」这句过时提示"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """        <span v-if="stats.lost" class="stats-note-lost">另有 {{ stats.lost }} 件「丢失待查」在下方清单里等你收尾（业务状态筛「丢失待查」）。</span>\n"""
assert t.count(old) == 1, t.count(old)
t = t.replace(old, "")

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('removed lost note')
