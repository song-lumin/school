# -*- coding: utf-8 -*-
"""丢失管理：无处罚结论的待处置工单改成「确认·结案」一键执行"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old_btn = """                <el-button v-if="row.disputeId && [0, 3, 4].includes(row.disputeStatus)" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else-if="row.disputeId" class="sub-meta">工单已结案</span>
                <span v-else class="sub-meta">站点处理</span>
"""
assert t.count(old_btn) == 1, t.count(old_btn)
new_btn = """                <el-button
                  v-if="row.disputeId && row.disputeStatus === 4 && NO_PENALTY_VERDICTS.includes(row.siteVerdict)"
                  size="small"
                  type="primary"
                  :loading="closingLost === row.disputeId"
                  @click="closeLostDispute(row)"
                >确认·结案</el-button>
                <el-button v-else-if="row.disputeId && [0, 3, 4].includes(row.disputeStatus)" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else-if="row.disputeId" class="sub-meta">工单已结案</span>
                <span v-else class="sub-meta">站点处理</span>
"""
t = t.replace(old_btn, new_btn)

anchor = """const gotoDispute = (id: number) => {
  window.location.href = '/admin?tab=disputes&dispute=' + id
}
"""
assert t.count(anchor) == 1, t.count(anchor)
new_fn = anchor + """
// 丢失工单里，站点结论本身不带处罚的（误报 / 被别人拿走 / 申诉不成立）——系统这边一键结案，谁都不扣分
const NO_PENALTY_VERDICTS = ['NF_FOUND', 'NF_STOLEN', 'REJECT']
const LOST_VERDICT_NOTE: Record<string, string> = {
  NF_FOUND: '实物在站属误报，不扣任何积分，物品保持原状',
  NF_STOLEN: '实物被他人取走，无责任人，不扣任何积分，物品按丢失留在丢失管理',
  REJECT: '申诉不成立，不扣任何积分'
}
const closingLost = ref<number | null>(null)
const closeLostDispute = async (row: any) => {
  if (closingLost.value) return
  closingLost.value = row.disputeId
  try {
    await disputeApi.applyCredit(row.disputeId, {
      action: 'EXECUTE',
      note: LOST_VERDICT_NOTE[row.siteVerdict] || '按站点结论执行，不扣任何积分'
    })
    ElMessage.success('工单已结案，点位负责人已收到回执')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '结案失败')
  } finally {
    closingLost.value = null
  }
}
"""
t = t.replace(anchor, new_fn)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('one-click lost close added')
