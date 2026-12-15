# -*- coding: utf-8 -*-
"""前端：丢失管理页签 + 丢失工单一键确认"""
import io, os

ROOT = r"D:\codex\codex-data\schoollose\frontend\src"


def patch(path, pairs):
    full = os.path.join(ROOT, path)
    raw = io.open(full, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    txt = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert txt.count(old) == 1, '%s anchor=%d %s' % (path, txt.count(old), old[:70])
        txt = txt.replace(old, new)
    io.open(full, 'w', encoding='utf-8', newline='').write(txt.replace('\n', '\r\n') if crlf else txt)
    print('patched', path)


# 1) api（已单独生效过，这里跳过）
if False:
    patch(r"api\index.ts", [(
        """  /** 丢失待查(8) → 确认丢失：归档结束 */
  lostConfirmed(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-confirm`)
  }""",
        """  /** 丢失待查(8) → 确认丢失：归档结束 */
  lostConfirmed(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-confirm`)
  },

  /** 丢失管理清单：all / pending(未找回) / recovered(已找回) / closed(已确认丢失) */
  lostItems(state: 'all' | 'pending' | 'recovered' | 'closed' = 'all') {
    return request.get<any, ApiResponse<any[]>>('/drop-points/lost/list', { params: { state } })
  }""")])

# 2) AdminView：新页签
patch(r"views\AdminView.vue", [
    (
        """      </el-tab-pane>

      <el-tab-pane label="风控预警" name="risk">""",
        """      </el-tab-pane>

      <el-tab-pane label="丢失管理" name="lost">
        <el-card>
          <div class="lost-bar">
            <el-radio-group v-model="lostState">
              <el-radio-button value="pending">未找回 {{ lostCount.pending }}</el-radio-button>
              <el-radio-button value="recovered">已找回 {{ lostCount.recovered }}</el-radio-button>
              <el-radio-button value="all">全部 {{ lostCount.all }}</el-radio-button>
            </el-radio-group>
            <span class="lost-tip">
              站点把工单判成「丢失待查」后，物品进这里收尾：未找回可以选择「已找回 · 重新公开」或「确认丢失 · 归档」；找回后物品自动回到公开待认领，曾因丢失终止的认领人可重新申请。
            </span>
          </div>
          <el-table :data="lostItems" v-loading="lostLoading" stripe>
            <el-table-column prop="id" label="ID" width="70" />
            <el-table-column label="物品" min-width="210">
              <template #default="{ row }">
                <div class="lost-item">
                  <el-image
                    v-if="row.coverImage"
                    :src="row.coverImage"
                    :preview-src-list="[row.coverImage]"
                    fit="cover"
                    class="lost-thumb"
                  />
                  <div>
                    <div class="lost-title">{{ row.title }}</div>
                    <div class="sub-meta">{{ row.category }} · 判为丢失 {{ fmtDt(row.lostAt) }}</div>
                  </div>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="pointName" label="站点" width="150" />
            <el-table-column prop="founderName" label="发布人" width="100" />
            <el-table-column label="丢失管理状态" width="190">
              <template #default="{ row }">
                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  已找回 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>
                <el-tag v-else-if="row.itemStatus === 4" type="info" size="small">已确认丢失 · 已归档</el-tag>
                <el-tag v-else type="danger" size="small">未找回</el-tag>
                <div v-if="row.itemStatus === 1" class="sub-meta">已重新公开待认领</div>
                <div v-else-if="row.itemStatus === 3" class="sub-meta">找回后已被领取</div>
              </template>
            </el-table-column>
            <el-table-column label="关联工单" width="110">
              <template #default="{ row }">
                <el-button v-if="row.disputeId" link type="primary" @click="gotoDispute(row.disputeId)">
                  #{{ row.disputeId }}
                </el-button>
                <span v-else class="sub-meta">—</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="250" fixed="right">
              <template #default="{ row }">
                <template v-if="row.itemStatus === 8">
                  <el-button size="small" type="success" :loading="row.__rec" @click="markLostRecovered(row)">
                    标记已找回
                  </el-button>
                  <el-button size="small" type="danger" plain :loading="row.__conf" @click="markLostConfirmed(row)">
                    确认丢失
                  </el-button>
                </template>
                <span v-else class="sub-meta">已收尾，无需操作</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="风控预警" name="risk">"""),
    # 申诉工单：丢失类直接一键确认，不走积分弹窗
    (
        """                <el-button v-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>""",
        """                <el-button
                  v-if="row.status === 4 && row.siteDispose === 'LOST'"
                  link
                  type="danger"
                  @click="confirmLostDirect(row)"
                >
                  确认丢失 · 结案
                </el-button>
                <el-button v-else-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>"""),
    (
        """                <el-tag :type="DISPUTE_STATUS_MAP[row.status]?.type">
                  {{ DISPUTE_STATUS_MAP[row.status]?.text }}
                </el-tag>""",
        """                <el-tag :type="row.status === 4 && row.siteDispose === 'LOST' ? 'danger' : DISPUTE_STATUS_MAP[row.status]?.type">
                  {{ row.status === 4 && row.siteDispose === 'LOST' ? '待确认丢失' : DISPUTE_STATUS_MAP[row.status]?.text }}
                </el-tag>"""),
    # 脚本逻辑
    (
        """const openDisputeCredit = (row: DisputeVO) => {""",
        """// ---------- 丢失管理：站点判成「丢失待查」之后的收尾池 ----------
const lostState = ref<'all' | 'pending' | 'recovered'>('pending')
const allLost = ref<any[]>([])
const lostLoading = ref(false)
const lostCount = ref({ all: 0, pending: 0, recovered: 0 })
const lostItems = computed(() => {
  if (lostState.value === 'pending') return allLost.value.filter((r: any) => r.itemStatus === 8)
  if (lostState.value === 'recovered') return allLost.value.filter((r: any) => r.lostRecoveredAt)
  return allLost.value
})
const fmtDt = (v?: string) => (v ? String(v).replace('T', ' ').slice(0, 16) : '—')

const loadLostItems = async () => {
  lostLoading.value = true
  try {
    const res = await dropPointApi.lostItems('all')
    allLost.value = res.data || []
    lostCount.value = {
      all: allLost.value.length,
      pending: allLost.value.filter((r: any) => r.itemStatus === 8).length,
      recovered: allLost.value.filter((r: any) => r.lostRecoveredAt).length
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '丢失清单加载失败')
  } finally {
    lostLoading.value = false
  }
}

const markLostRecovered = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认「${row.title}」已经找回？\\n确认后：物品重新公开待认领、公开时间重新计时，此前因丢失终止的认领人可再次申请。`,
      '标记已找回 · 重新公开',
      { type: 'success', confirmButtonText: '确认找回', cancelButtonText: '再想想' }
    )
  } catch {
    return
  }
  row.__rec = true
  try {
    await dropPointApi.lostRecovered(row.pointId, row.id)
    ElMessage.success('已标记找回：物品重新公开待认领')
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
}

/** 丢失类工单不走积分弹窗：点确定即结案·通过，物品直接进丢失管理的「未找回」 */
const confirmLostDirect = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认「${row.itemTitle || '该物品'}」未能找回？\\n点确定后：工单直接结案·通过，物品进入「丢失管理」未找回区，无需回滚积分，申诉人与站点都会收到回执。`,
      '确认丢失 · 结案',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await disputeApi.applyCredit(row.id, {
      action: 'EXECUTE',
      note: '站点核查确认实物未能找回，本单按丢失结案（无需回滚积分）。'
    })
    ElMessage.success('已确认丢失：工单结案·通过，物品已进入丢失管理')
    await loadAdminDisputes()
    if (activeTab.value === 'lost') await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '确认失败')
  }
}

const gotoDispute = (id: number) => {
  window.location.href = '/admin?tab=disputes&dispute=' + id
}

const openDisputeCredit = (row: DisputeVO) => {"""),
    # 切页签自动加载
    (
        """  if (tab === 'reports' && !reports.value.length) loadReports()""",
        """  if (tab === 'reports' && !reports.value.length) loadReports()
  if (tab === 'lost' && !allLost.value.length) loadLostItems()"""),
    # 样式
    (
        """.sub-meta { font-size: 11px; color: #909399; margin-top: 2px; }""",
        """.sub-meta { font-size: 11px; color: #909399; margin-top: 2px; }
.lost-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px; margin-bottom: 12px; }
.lost-tip { font-size: 12.5px; color: #7a8a81; line-height: 1.6; flex: 1 1 420px; }
.lost-item { display: flex; align-items: center; gap: 10px; }
.lost-thumb { width: 44px; height: 44px; border-radius: 6px; flex: 0 0 44px; }
.lost-title { font-size: 13px; font-weight: 600; color: #22302a; }""")])

print('DONE')
