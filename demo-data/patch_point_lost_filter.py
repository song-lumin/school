# -*- coding: utf-8 -*-
"""点位工作台「丢失物品」加筛选：状态（全部/丢失/已找回）+ 分类"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 表格上方加筛选条
old = """        <el-tab-pane :label="lostTabLabel" name="lost">
          <el-table :data="lostList" v-loading="loading" stripe style="margin-top: 12px">
"""
assert t.count(old) == 1, t.count(old)
new = """        <el-tab-pane :label="lostTabLabel" name="lost">
          <div class="filter-bar" style="margin-top: 4px">
            <el-radio-group v-model="lostFilter.state">
              <el-radio-button value="all">全部 {{ lostList.length }}</el-radio-button>
              <el-radio-button value="lost">丢失 {{ lostPendingCount }}</el-radio-button>
              <el-radio-button value="recovered">已找回 {{ lostList.length - lostPendingCount }}</el-radio-button>
            </el-radio-group>
            <el-select v-model="lostFilter.category" placeholder="全部分类" clearable style="width: 150px">
              <el-option v-for="c in lostCategories" :key="c" :label="c" :value="c" />
            </el-select>
          </div>
          <el-table :data="lostFiltered" v-loading="loading" stripe style="margin-top: 12px">
"""
t = t.replace(old, new)

# 2) 脚本里加筛选状态与计算属性
anchor = """/** 丢失物品：实物已不在站，只在本页签处理「找回」与下架 */
const lostList = computed(() => inventory.value.filter(r => r.item.itemStatus === 8))
const lostTabLabel = computed(() => `丢失物品 (${lostList.value.length})`)
"""
assert t.count(anchor) == 1, t.count(anchor)
new_anchor = anchor + """
const lostFilter = reactive<{ state: 'all' | 'lost' | 'recovered'; category: string }>({ state: 'all', category: '' })
const lostPendingCount = computed(() => lostList.value.filter(r => !r.item.lostRecoveredAt).length)
const lostCategories = computed(() => {
  const set = new Set<string>()
  lostList.value.forEach(r => { if (r.item.category) set.add(r.item.category as string) })
  return [...set]
})
const lostFiltered = computed(() => lostList.value.filter(r => {
  if (lostFilter.state === 'lost' && r.item.lostRecoveredAt) return false
  if (lostFilter.state === 'recovered' && !r.item.lostRecoveredAt) return false
  if (lostFilter.category && r.item.category !== lostFilter.category) return false
  return true
}))
"""
t = t.replace(anchor, new_anchor)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost filter added')
