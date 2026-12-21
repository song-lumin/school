# -*- coding: utf-8 -*-
"""管理工作台「丢失管理」不再提供找回：找回归点位，积分处置归系统管理员"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 页签顶部加一句分工说明（一行，不铺开）
old = """          <div class="lost-bar">
            <el-radio-group v-model="lostState">
"""
assert t.count(old) == 1
t = t.replace(old, """          <div class="lost-bar">
            <el-radio-group v-model="lostState">
""")
old_after = """            </el-radio-group>
          </div>
"""
assert t.count(old_after) >= 1
# 只替换丢失页签中的这一处（第一次出现的就在 lost-bar 后）
first = t.index(old_after, t.index('name="lost"'))
t = t[:first] + """            </el-radio-group>
            <span class="sub-meta">找回由点位管理员在「点位工作台 · 丢失物品」操作，这里只做积分处置</span>
          </div>
""" + t[first + len(old_after):]

# 2) 操作列改为「处置积分」
old_op = """            <el-table-column label="操作" width="120" fixed="right">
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
            </el-table-column>
"""
assert t.count(old_op) == 1
t = t.replace(old_op, """            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button v-if="row.disputeId" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else class="sub-meta">站点处理</span>
              </template>
            </el-table-column>
""")

# 3) 删掉 markLostRecovered 函数
old_fn = """const markLostRecovered = async (row: any) => {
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
}

"""
assert t.count(old_fn) == 1
t = t.replace(old_fn, "")

# 4) 注释改口径
old_c = """// ---------- 丢失管理：站点判成「丢失待查」之后的收尾池 ----------
"""
assert t.count(old_c) == 1
t = t.replace(old_c, """// ---------- 丢失管理：全校丢失看板（找回由点位做，这里只跳工单处置积分） ----------
""")

assert 'markLostRecovered' not in t
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('admin lost tab: recover removed, credit only')
