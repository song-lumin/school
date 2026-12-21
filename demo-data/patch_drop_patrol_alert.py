# -*- coding: utf-8 -*-
"""删掉点位工作台在站清单上方「巡检要点：…」整段说明"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """          <el-alert type="info" :closable="false" style="margin:12px 0"
            title="巡检要点：对照本清单清点实物。若同一实物对应多条招领帖（重复/虚假投放），选中可疑帖点'管理员下架'并填写原因；失主已先领取的，查看领取凭证后点'核对补发'。" />
"""
assert t.count(old) == 1
t = t.replace(old, "")

assert '巡检要点' not in t
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('patrol alert removed')
