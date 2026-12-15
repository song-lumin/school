# -*- coding: utf-8 -*-
"""丢失导致的认领终止：不再显示「已拒绝」，改中性「物品丢失·终止」，明示不归责"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# ---- 1) 我的认领：状态列 ----
old_col = """          <el-table-column prop="applyStatus" label="状态" width="110">
            <template #default="{ row }">
              <el-tag size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
              </el-tag>
            </template>
          </el-table-column>
"""
assert t.count(old_col) == 1, ('col-my', t.count(old_col))
new_col = """          <el-table-column prop="applyStatus" label="状态" width="130">
            <template #default="{ row }">
              <el-tag v-if="lostTerminated(row)" size="small" type="info">物品丢失 · 终止</el-tag>
              <el-tag v-else size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
              </el-tag>
            </template>
          </el-table-column>
"""
t = t.replace(old_col, new_col)

# ---- 2) 我的认领：操作列 applyStatus===2 分支拆两种 ----
old_alert = """              <el-alert v-else-if="row.applyStatus === 2" type="error" :closable="false" style="margin-bottom: 6px">
                本次申请未通过：{{ row.rejectReason || '站点未通过本次认领' }}
                <div v-if="row.rejectReason && row.rejectReason.includes('物品丢失')" style="margin-top: 4px; color: #606266">
                  物品丢失不计入你的责任，也不影响诚信分。
                </div>
              </el-alert>
"""
assert t.count(old_alert) == 1, ('alert-my', t.count(old_alert))
new_alert = """              <el-alert v-else-if="row.applyStatus === 2 && lostTerminated(row)" type="info" :closable="false" style="margin-bottom: 6px">
                认领已终止（物品丢失）：{{ row.rejectReason || '站点核查确认实物已不在站' }}
                <div style="margin-top: 4px; color: #606266">
                  这不是你被驳回：不计驳回次数、不扣诚信分。物品已找回的，站点会直接通知你到站领取。
                </div>
              </el-alert>
              <el-alert v-else-if="row.applyStatus === 2" type="error" :closable="false" style="margin-bottom: 6px">
                本次申请未通过：{{ row.rejectReason || '站点未通过本次认领' }}
              </el-alert>
"""
t = t.replace(old_alert, new_alert)

# ---- 3) 收到的申请（发布人视角）状态列同样区分 ----
old_col2 = """                <el-table-column prop="applyStatus" label="状态" width="100">
                  <template #default="{ row }">
                    <el-tag size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                      {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
                    </el-tag>
                  </template>
                </el-table-column>
"""
assert t.count(old_col2) == 1, ('col-recv', t.count(old_col2))
new_col2 = """                <el-table-column prop="applyStatus" label="状态" width="130">
                  <template #default="{ row }">
                    <el-tag v-if="lostTerminated(row)" size="small" type="info">物品丢失 · 终止</el-tag>
                    <el-tag v-else size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                      {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
                    </el-tag>
                  </template>
                </el-table-column>
"""
t = t.replace(old_col2, new_col2)

# ---- 4) helper：判定「因丢失而终止」 ----
anchor = """const formatTime = (time?: string | null) => {
  if (!time) return '-'
  return time.replace('T', ' ').slice(0, 16)
}
"""
assert t.count(anchor) == 1, ('anchor', t.count(anchor))
new_anchor = anchor + """
/** 因物品丢失而终止的申请：状态仍存在库里为「驳回」，但对失主不归责 */
const lostTerminated = (row: ClaimApply): boolean =>
  row.applyStatus === 2 && ((row.rejectReason || '').includes('物品丢失') || row.itemLostRecoveredAt != null && row.itemStatus === 8)
"""
t = t.replace(anchor, new_anchor)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost terminated labeling ok')
