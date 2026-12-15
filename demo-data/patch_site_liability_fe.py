import io
import sys

path = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(path, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")


def rep(old, new, tag):
    global text
    n = text.count(old)
    if n != 1:
        print("FAIL %s count=%d" % (tag, n))
        sys.exit(1)
    text = text.replace(old, new)
    print("OK %s" % tag)


# 1) 状态列加「站点督办中 / 已处置」标签
old_status = '''            <el-table-column label="状态" width="176">
              <template #default="{ row }">
                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  找到 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>
                <el-tag v-else-if="row.itemStatus === 4" type="info" size="small">已归档</el-tag>
                <el-tag v-else type="danger" size="small">丢失</el-tag>
              </template>
            </el-table-column>'''
new_status = '''            <el-table-column label="状态" width="196">
              <template #default="{ row }">
                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  找到 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>
                <el-tag v-else-if="row.itemStatus === 4" type="info" size="small">已归档</el-tag>
                <el-tag v-else type="danger" size="small">丢失</el-tag>
                <div v-if="row.liabilityId" style="margin-top: 4px;">
                  <el-tag :type="row.liabilityStatus === 1 ? 'info' : 'warning'" size="small" effect="plain">
                    {{ row.liabilityStatus === 1 ? '站点已处置' : '站点督办中' }}
                  </el-tag>
                </div>
              </template>
            </el-table-column>'''
rep(old_status, new_status, "status-column")

# 2) 操作列：下面多一行「保管不当 / 标记已处置」
old_op = '''            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button
                  v-if="row.disputeId && row.disputeStatus === 4 && NO_PENALTY_VERDICTS.includes(row.siteVerdict)"
                  size="small"
                  type="primary"
                  :loading="closingLost === row.disputeId"
                  @click="closeLostDispute(row)"
                >确认·结案</el-button>
                <el-button v-else-if="row.disputeId && [0, 3, 4].includes(row.disputeStatus)" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else-if="row.disputeId" class="sub-meta">工单已结案</span>
                <span v-else class="sub-meta">站点处理</span>
              </template>
            </el-table-column>'''
new_op = '''            <el-table-column label="操作" width="196" fixed="right">
              <template #default="{ row }">
                <div class="op-row">
                  <el-button
                    v-if="row.disputeId && row.disputeStatus === 4 && NO_PENALTY_VERDICTS.includes(row.siteVerdict)"
                    size="small"
                    type="primary"
                    :loading="closingLost === row.disputeId"
                    @click="closeLostDispute(row)"
                  >确认·结案</el-button>
                  <el-button v-else-if="row.disputeId && [0, 3, 4].includes(row.disputeStatus)" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                  <span v-else-if="row.disputeId" class="sub-meta">工单已结案</span>
                  <span v-else class="sub-meta">站点处理</span>
                </div>
                <div class="op-row" style="margin-top: 4px;">
                  <el-button
                    v-if="!row.liabilityId"
                    link
                    type="warning"
                    size="small"
                    :loading="flaggingCustody === row.id"
                    @click="flagCustody(row)"
                  >保管不当</el-button>
                  <el-button
                    v-else-if="row.liabilityStatus === 0"
                    link
                    type="primary"
                    size="small"
                    :loading="resolvingCustody === row.liabilityId"
                    @click="resolveCustody(row)"
                  >标记已处置</el-button>
                  <span v-else class="sub-meta">督办已闭环</span>
                </div>
              </template>
            </el-table-column>'''
rep(old_op, new_op, "op-column")

# 3) 顶部说明：一行小字
old_hint = '''            <span class="sub-meta">找回由点位管理员在「点位工作台 · 丢失物品」操作，这里只做积分处置</span>'''
new_hint = '''            <span class="sub-meta">找回在「点位工作台 · 丢失物品」做；「保管不当」点一下即生成站点督办，不扣学生分</span>'''
rep(old_hint, new_hint, "hint")

# 4) 脚本：两个动作
old_js = '''const openDisputeCredit = (row: DisputeVO) => {'''
new_js = '''// 站点保管督办：点一下即生效，只通知站点，不碰学生诚信分
const flaggingCustody = ref<number | null>(null)
const flagCustody = async (row: any) => {
  if (flaggingCustody.value) return
  flaggingCustody.value = row.id
  try {
    await dropPointApi.flagSiteCustody(
      row.id,
      '物品在站保管期间被他人拿走，站点保管措施不到位，记入线下赔偿与督办'
    )
    ElMessage.success('已生成站点督办，点位负责人已收到通知')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '认定失败')
  } finally {
    flaggingCustody.value = null
  }
}

const resolvingCustody = ref<number | null>(null)
const resolveCustody = async (row: any) => {
  if (resolvingCustody.value || !row.liabilityId) return
  resolvingCustody.value = row.liabilityId
  try {
    await dropPointApi.resolveSiteLiability(row.liabilityId, '站点已说明保管经过并完成赔偿/整改')
    ElMessage.success('督办已标记为处置完成')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '标记失败')
  } finally {
    resolvingCustody.value = null
  }
}

const openDisputeCredit = (row: DisputeVO) => {'''
rep(old_js, new_js, "script")

# 5) 样式
old_css = '''.lost-item { display: flex; align-items: center; gap: 10px; }'''
new_css = '''.lost-item { display: flex; align-items: center; gap: 10px; }
.op-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }'''
rep(old_css, new_css, "css")

out = text.replace("\n", "\r\n") if crlf else text
io.open(path, "w", encoding="utf-8", newline="").write(out)
print("WROTE crlf=%s chars=%d" % (crlf, len(out)))
