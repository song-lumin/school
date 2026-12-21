# -*- coding: utf-8 -*-
"""丢失池简化：默认丢失态、只留「找回」一个按钮、点完不弹大段确认"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1 筛选文案
for old, new in [
    ('<el-radio-button value="pending">未找回 {{ lostCount.pending }}</el-radio-button>',
     '<el-radio-button value="pending">丢失 {{ lostCount.pending }}</el-radio-button>'),
    ('<el-radio-button value="recovered">已找回 {{ lostCount.recovered }}</el-radio-button>',
     '<el-radio-button value="recovered">找到 {{ lostCount.recovered }}</el-radio-button>'),
]:
    assert t.count(old) == 1, old
    t = t.replace(old, new)

# 2 状态列 + 操作列
old_block = '''            <el-table-column label="丢失管理状态" width="190">
              <template #default="{ row }">
                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  已找回 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>
                <el-tag v-else-if="row.itemStatus === 4" type="info" size="small">已确认丢失 · 已归档</el-tag>
                <el-tag v-else type="danger" size="small">未找回</el-tag>
                <div v-if="row.lostRecoveredAt" class="sub-meta">线下已交还/可取，不再走线上认领</div>
              </template>
            </el-table-column>'''
new_block = '''            <el-table-column label="状态" width="176">
              <template #default="{ row }">
                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  找到 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>
                <el-tag v-else-if="row.itemStatus === 4" type="info" size="small">已归档</el-tag>
                <el-tag v-else type="danger" size="small">丢失</el-tag>
              </template>
            </el-table-column>'''
assert t.count(old_block) == 1
t = t.replace(old_block, new_block)

old_ops = '''            <el-table-column label="操作" width="250" fixed="right">
              <template #default="{ row }">
                <template v-if="row.itemStatus === 8 && !row.lostRecoveredAt">
                  <el-button size="small" type="success" :loading="row.__rec" @click="markLostRecovered(row)">
                    标记已找回
                  </el-button>
                  <el-button size="small" type="danger" plain :loading="row.__conf" @click="markLostConfirmed(row)">
                    确认丢失
                  </el-button>
                </template>
                <span v-else class="sub-meta">已收尾，无需操作</span>
              </template>
            </el-table-column>'''
new_ops = '''            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button
                  v-if="row.itemStatus === 8 && !row.lostRecoveredAt"
                  size="small"
                  type="success"
                  :loading="row.__rec"
                  @click="markLostRecovered(row)"
                >
                  找回
                </el-button>
                <span v-else class="sub-meta">无需操作</span>
              </template>
            </el-table-column>'''
assert t.count(old_ops) == 1
t = t.replace(old_ops, new_ops)

# 3 脚本：找回不弹确认框；删掉「确认丢失」
old_fn = '''const markLostRecovered = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认「${row.title}」已经找回？\\n确认后：只把丢失管理这条改成「已找回」，物品不重新公开、也不重开线上认领，由失主线下联系站点取回。`,
      '标记已找回 · 线下自取',
      { type: 'success', confirmButtonText: '确认找回', cancelButtonText: '再想想' }
    )
  } catch {
    return
  }
  row.__rec = true
  try {
    await dropPointApi.lostRecovered(row.pointId, row.id)
    ElMessage.success('已标记找回：这条转入「已找回」，实物由失主线下取回')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  } finally {
    row.__rec = false
  }
}

const markLostConfirmed = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认「${row.title}」确实找不回来了？\\n确认后：物品归档结束，不再回到公开池；这一单到此终止，不影响任何人的诚信分。`,
      '确认丢失 · 归档',
      { type: 'warning', confirmButtonText: '确认丢失', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  row.__conf = true
  try {
    await dropPointApi.lostConfirmed(row.pointId, row.id)
    ElMessage.success('已确认丢失：物品归档结束')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  } finally {
    row.__conf = false
  }
}'''
new_fn = '''const markLostRecovered = async (row: any) => {
  if (row.__rec) return
  row.__rec = true
  try {
    await dropPointApi.lostRecovered(row.pointId, row.id)
    ElMessage.success('已标记为找到')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '操作失败')
  } finally {
    row.__rec = false
  }
}'''
assert t.count(old_fn) == 1
t = t.replace(old_fn, new_fn)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost pool simplified')
