# -*- coding: utf-8 -*-
"""系统管理员也要能在纠纷核验页对「待积分处置」的工单点处置：
1) PointAdminView 纠纷行加「处置积分」按钮，跳到管理工作台并自动打开处置弹窗
2) AdminView 支持 ?tab=disputes&dispute=xxx，无需回滚的工单预填一句结案说明
"""
import io

BASE = r"D:\codex\codex-data\schoollose\frontend\src\views"


def patch(path, pairs):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    norm = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert norm.count(old) == 1, (path, norm.count(old), old[:60])
        norm = norm.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='').write(norm.replace('\n', '\r\n') if crlf else norm)
    print('OK', path.split('\\')[-1], 'crlf=', crlf)


# ---------- PointAdminView ----------
patch(BASE + r"\PointAdminView.vue", [
('''            <el-table-column label="操作" width="260" fixed="right">
              <template #default="{ row }">
                <el-button size="small" type="primary" plain @click="openDisputeCheck(row)">''',
'''            <el-table-column label="操作" :width="isSysAdmin ? 340 : 260" fixed="right">
              <template #default="{ row }">
                <el-button v-if="isSysAdmin && row.status === 4" size="small" type="warning" @click="gotoDisputeCredit(row)">处置积分</el-button>
                <el-button size="small" type="primary" plain @click="openDisputeCheck(row)">'''),

('''watch(selectedPointId, () => fetchAll())''',
'''/** 系统管理员视角：本页只核事实，积分处置回管理工作台执行（无需回滚的也在那里点确定结案） */
const gotoDisputeCredit = (row: any) => {
  window.location.href = `/admin?tab=disputes&dispute=${row.id}`
}

watch(selectedPointId, () => fetchAll())'''),
])

# ---------- AdminView ----------
patch(BASE + r"\AdminView.vue", [
("import { ref, computed, onMounted, nextTick, watch } from 'vue'",
 "import { ref, computed, onMounted, nextTick, watch } from 'vue'\nimport { useRoute } from 'vue-router'"),

("const activeTab = ref('dashboard')",
 "const activeTab = ref('dashboard')\nconst route = useRoute()"),

('''    itemDispose: row.siteDispose || 'NONE',
    note: ''
  }
  disputeCreditVisible.value = true''',
'''    itemDispose: row.siteDispose || 'NONE',
    // 站点没建议回滚项的（例如判成丢失待查），预填一句结案说明，管理员确认即可
    note: suggest.length ? '' : '按站点结论执行：本单无需回滚积分，确认结案。'
  }
  disputeCreditVisible.value = true'''),

("onMounted(loadDashboard)",
'''onMounted(async () => {
  await loadDashboard()
  // 从点位工作台「处置积分」跳过来：直接落到申诉工单并打开该单的处置弹窗
  if (route.query.tab === 'disputes') {
    activeTab.value = 'disputes'
    if (route.query.dispute) disputeFilter.value.status = 4
    await loadAdminDisputes()
    const target = String(route.query.dispute || '')
    if (target) {
      const row = adminDisputes.value.find((d: any) => String(d.id) === target)
      if (row && row.status === 4) openDisputeCredit(row as any)
    }
  }
})'''),
])

print('ALL DONE')
