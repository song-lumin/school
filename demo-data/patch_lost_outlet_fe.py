# -*- coding: utf-8 -*-
"""丢失待查(8)闭环：前端改动
1) api/index.ts 加 lostRecovered / lostConfirmed
2) PointAdminView 操作列加两个按钮、业务状态加「丢失待查」、加两个处理函数
"""
import io

BASE = r"D:\codex\codex-data\schoollose\frontend\src"

def patch(path, old, new):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    norm = raw.replace('\r\n', '\n')
    n = norm.count(old)
    assert n == 1, 'anchor count=%d in %s' % (n, path)
    norm = norm.replace(old, new)
    out = norm.replace('\n', '\r\n') if crlf else norm
    io.open(path, 'w', encoding='utf-8', newline='').write(out)
    print('OK', path.split('\\')[-1], 'crlf=', crlf)

# ---------- 1. api/index.ts ----------
api_path = BASE + r"\api\index.ts"
patch(api_path,
'''  returnItemIn(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/return-in`)
  }
}''',
'''  returnItemIn(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/return-in`)
  },

  /** 丢失待查(8) → 已找回：重新公开待认领，计时复位 */
  lostRecovered(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-recovered`)
  },

  /** 丢失待查(8) → 确认丢失：归档结束 */
  lostConfirmed(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-confirm`)
  }
}''')

# ---------- 2. PointAdminView ----------
view_path = BASE + r"\views\PointAdminView.vue"

# 2.1 业务状态筛选项
patch(view_path,
'''              <el-option label="待核对" value="checking" />
              <el-option label="已核对" value="checked" />''',
'''              <el-option label="待核对" value="checking" />
              <el-option label="已核对" value="checked" />
              <el-option label="丢失待查" value="lost" />''')

# 2.2 操作列加两个按钮 + 列宽 300 -> 400
patch(view_path,
'''            <el-table-column label="操作" width="300" fixed="right">
              <template #default="{ row }">
                <el-button v-if="row.item.itemStatus === 7" type="success" size="small" :loading="returnInLoading" @click="handleReturnIn(row)">确认归还入库</el-button>''',
'''            <el-table-column label="操作" width="400" fixed="right">
              <template #default="{ row }">
                <el-button v-if="row.item.itemStatus === 8" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·重新公开</el-button>
                <el-button v-if="row.item.itemStatus === 8" type="danger" size="small" plain :loading="lostConfirmLoading" @click="handleLostConfirmed(row)">确认丢失·归档</el-button>
                <el-button v-if="row.item.itemStatus === 7" type="success" size="small" :loading="returnInLoading" @click="handleReturnIn(row)">确认归还入库</el-button>''')

# 2.3 过滤逻辑
patch(view_path,
"      if (filter.value.biz === 'checked' && r.handInStatus !== 2) return false",
"      if (filter.value.biz === 'checked' && r.handInStatus !== 2) return false\n      if (filter.value.biz === 'lost' && st !== 8) return false")

# 2.4 loading 变量
patch(view_path,
"const returnInLoading = ref(false)",
"const returnInLoading = ref(false)\nconst lostRecoveredLoading = ref(false)\nconst lostConfirmLoading = ref(false)")

# 2.5 处理函数
patch(view_path,
'''watch(selectedPointId, () => fetchAll())''',
'''const handleLostRecovered = async (row: InventoryRow) => {
  if (!selectedPointId.value) return
  try {
    await ElMessageBox.confirm(
      `确认「${row.item.title}」实物已找回？找到后会重新公开待认领，公开时间重新计时；此前那次认领已终止，认领人（及其他人）可以重新申请。`,
      '已找回 · 重新公开',
      { confirmButtonText: '已找回，重新公开', cancelButtonText: '再确认一下', type: 'success' }
    )
  } catch { return }
  lostRecoveredLoading.value = true
  try {
    await dropPointApi.lostRecovered(selectedPointId.value, row.item.id)
    ElMessage.success('已标记为已找回：物品重新公开待认领，公开时间已重新计时')
    fetchAll()
  } finally { lostRecoveredLoading.value = false }
}

const handleLostConfirmed = async (row: InventoryRow) => {
  if (!selectedPointId.value) return
  try {
    await ElMessageBox.confirm(
      `确认「${row.item.title}」实物确实找不回？确认后物品归档结束，不再公开待认领，这一单到此终止；发布人此前已认定无责，诚信分不受影响，之后若有人送回仍需人工重新登记。`,
      '确认丢失 · 归档',
      { confirmButtonText: '确认丢失，归档', cancelButtonText: '再等等', type: 'warning' }
    )
  } catch { return }
  lostConfirmLoading.value = true
  try {
    await dropPointApi.lostConfirmed(selectedPointId.value, row.item.id)
    ElMessage.success('已确认丢失：物品归档结束，这一单到此终止')
    fetchAll()
  } finally { lostConfirmLoading.value = false }
}

watch(selectedPointId, () => fetchAll())''')

print('ALL DONE')
