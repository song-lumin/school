# -*- coding: utf-8 -*-
"""去掉重复的「物品丢失/认领终止」表述"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """              <el-alert v-else-if="row.applyStatus === 2 && lostTerminated(row)" type="info" :closable="false" style="margin-bottom: 6px">
                认领已终止（物品丢失）：{{ row.rejectReason || '站点核查确认实物已不在站' }}
                <div style="margin-top: 4px; color: #606266">
                  这不是你被驳回：不计驳回次数、不扣诚信分。物品已找回的，站点会直接通知你到站领取。
                </div>
              </el-alert>
"""
assert t.count(old) == 1, t.count(old)
new = """              <el-alert v-else-if="row.applyStatus === 2 && lostTerminated(row)" type="info" :closable="false" style="margin-bottom: 6px">
                {{ row.rejectReason || '物品丢失，本次认领终止' }}
                <div style="margin-top: 4px; color: #606266">
                  这不是你的责任：不计驳回次数、不扣诚信分。
                </div>
              </el-alert>
"""
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('dedup wording ok')
