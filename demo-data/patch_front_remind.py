# -*- coding: utf-8 -*-
"""前端：仪表盘待办提醒区 + 详情页去掉「全部管理」入口"""
import io

FE = r"D:\codex\codex-data\schoollose\frontend\src"


def rw(path, pairs, must_absent=()):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, (path, old[:60], t.count(old))
        t = t.replace(old, new)
    for s in must_absent:
        assert s not in t, (path, s)
    io.open(path, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


# 1) 类型
rw(FE + r"\types\index.ts", [(
    """  successClaims: number\n""",
    """  successClaims: number\n  pendingClaims?: number\n  pendingDisputes?: number\n""",
)])

# 2) API
rw(FE + r"\api\index.ts", [(
    """  getExpireWarnings() {""",
    """  /** type=CLAIM 提醒物品发布人审认领；type=DISPUTE 提醒点位负责人处理工单 */
  remindPending(type: 'CLAIM' | 'DISPUTE') {
    return request.post<any, ApiResponse<number>>('/admin/remind-pending', null, { params: { type } })
  },

  getExpireWarnings() {""",
)])

# 3) 仪表盘待办区
rw(FE + r"\views\AdminView.vue", [
    (
        """        <div class="stat-cards">
          <el-card v-for="s in statCards" :key="s.label" class="stat-card">
            <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
            <div v-if="s.sub" class="stat-sub">{{ s.sub }}</div>
          </el-card>
        </div>
""",
        """        <div class="stat-cards">
          <el-card v-for="s in statCards" :key="s.label" class="stat-card">
            <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
            <div v-if="s.sub" class="stat-sub">{{ s.sub }}</div>
          </el-card>
        </div>

        <el-row :gutter="16" style="margin-bottom: 16px">
          <el-col :span="12">
            <el-card shadow="never" class="todo-card">
              <div class="todo-inner">
                <div>
                  <div class="todo-num" :class="{ zero: !dashboard?.pendingClaims }">{{ dashboard?.pendingClaims ?? 0 }}</div>
                  <div class="todo-label">认领申请待审核</div>
                  <div class="todo-sub">发布人还没同意或驳回</div>
                </div>
                <el-button type="primary" :loading="reminding === 'CLAIM'" :disabled="!dashboard?.pendingClaims" @click="remindPending('CLAIM')">提醒发布人审核</el-button>
              </div>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card shadow="never" class="todo-card">
              <div class="todo-inner">
                <div>
                  <div class="todo-num" :class="{ zero: !dashboard?.pendingDisputes }">{{ dashboard?.pendingDisputes ?? 0 }}</div>
                  <div class="todo-label">工单待处理</div>
                  <div class="todo-sub">未处理 + 处理中</div>
                </div>
                <el-button type="warning" :loading="reminding === 'DISPUTE'" :disabled="!dashboard?.pendingDisputes" @click="remindPending('DISPUTE')">提醒点位负责人</el-button>
              </div>
            </el-card>
          </el-col>
        </el-row>
""",
    ),
    (
        """const renderCharts = () => {""",
        """const reminding = ref<'' | 'CLAIM' | 'DISPUTE'>('')

const remindPending = async (type: 'CLAIM' | 'DISPUTE') => {
  reminding.value = type
  try {
    const res = await adminApi.remindPending(type)
    ElMessage.success(res.message || ('已提醒 ' + (res.data ?? 0) + ' 人'))
    await loadDashboard()
  } catch (e: any) {
    ElMessage.error(e?.message || '提醒失败')
  } finally {
    reminding.value = ''
  }
}

const renderCharts = () => {""",
    ),
    (
        """.stat-cards {\n""",
        """.todo-card {\n  border-radius: 10px;\n}\n.todo-inner {\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap;\n}\n.todo-num {\n  font-size: 30px;\n  font-weight: 700;\n  color: #e6a23c;\n  line-height: 1.15;\n  font-variant-numeric: tabular-nums;\n}\n.todo-num.zero {\n  color: #909399;\n}\n.todo-label {\n  font-size: 15px;\n  margin-top: 2px;\n}\n.todo-sub {\n  font-size: 12.5px;\n  color: #8a9099;\n  margin-top: 2px;\n}\n\n.stat-cards {\n""",
    ),
])

# 4) 详情页去掉「全部管理」入口
rw(FE + r"\views\ItemDetailView.vue", [(
    """          <el-button link type="primary" @click="$router.push('/claims')">全部管理 <el-icon><ArrowRight /></el-icon></el-button>\n""",
    "",
)], must_absent=('全部管理',))

print('frontend remind + detail link OK')
