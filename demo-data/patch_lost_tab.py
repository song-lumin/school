# -*- coding: utf-8 -*-
"""点位工作台：丢失件移出「在站管理清单」，单列「丢失物品」页签"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 在站清单：业务状态筛选去掉「丢失待查」
old = """              <el-option label="已核对" value="checked" />\n              <el-option label="丢失待查" value="lost" />\n"""
assert t.count(old) == 1
t = t.replace(old, """              <el-option label="已核对" value="checked" />\n""")

# 2) 在站清单操作列：去掉「找回」（丢失件已不在此表）
old = """                <el-button v-if="row.item.itemStatus === 8 && !row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">找回</el-button>\n"""
assert t.count(old) == 1
t = t.replace(old, "")

# 3) 新增「丢失物品」页签（在站清单之后）
anchor = """            <template #empty><el-empty description="在站暂无物品" /></template>\n          </el-table>\n        </el-tab-pane>\n"""
assert t.count(anchor) == 1
lost_pane = """            <template #empty><el-empty description="在站暂无物品" /></template>
          </el-table>
        </el-tab-pane>

        <el-tab-pane :label="lostTabLabel" name="lost">
          <el-table :data="lostList" v-loading="loading" stripe style="margin-top: 12px">
            <el-table-column prop="item.id" label="ID" width="70" />
            <el-table-column label="图片" width="80">
              <template #default="{ row }">
                <el-image
                  v-if="row.item.images && row.item.images.length && !isPlaceholderImage(row.item.images[0])"
                  :src="row.item.images[0]"
                  :preview-src-list="row.item.images"
                  fit="cover"
                  style="width:48px;height:48px;border-radius:4px"
                  preview-teleported
                >
                  <template #error><div class="thumb-fallback"><el-icon><Box /></el-icon></div></template>
                </el-image>
                <div v-else class="thumb-fallback"><el-icon><Box /></el-icon></div>
              </template>
            </el-table-column>
            <el-table-column label="物品" min-width="220">
              <template #default="{ row }">
                <router-link :to="`/items/${row.item.id}`" class="item-link">{{ row.item.title }}</router-link>
                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
              </template>
            </el-table-column>
            <el-table-column label="分类" width="110">
              <template #default="{ row }"><el-tag size="small">{{ row.item.category || '-' }}</el-tag></template>
            </el-table-column>
            <el-table-column label="状态" width="190">
              <template #default="{ row }">
                <el-tag v-if="row.item.lostRecoveredAt" size="small" type="success">{{ formatTime(row.item.lostRecoveredAt) }} 已找回</el-tag>
                <el-tag v-else size="small" type="danger">丢失</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="240" fixed="right">
              <template #default="{ row }">
                <el-button v-if="!row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">找回</el-button>
                <el-button type="danger" size="small" plain @click="openTakedownDialog(row)">管理员下架</el-button>
              </template>
            </el-table-column>
            <template #empty><el-empty description="本站点暂无丢失物品" /></template>
          </el-table>
        </el-tab-pane>
"""
t = t.replace(anchor, lost_pane)

# 4) 统计：丢失件不计入「在站」与核对统计
old_stats = """  inventory.value.forEach(r => {
    if (isArchived(r)) return
    const st = r.item.itemStatus
    if (st === 6) s.pending++
    if (st === 1 || st === 2) s.placed++
    if (st === 3 && withinWarranty(r)) s.picked++
    // 在站实物 = 此刻还在站点的件：公开 + 认领中 + 待归还（丢失待查的实物已不在，单列）
    if (st === 1 || st === 2 || st === 7) s.onSite++
    if (st === 8) s.lost++
    if (r.handInStatus === 1) s.checking++
    if (r.handInStatus === 2) s.checked++
  })
"""
assert t.count(old_stats) == 1
new_stats = """  inventory.value.forEach(r => {
    if (isArchived(r)) return
    const st = r.item.itemStatus
    // 丢失 = 实物已不在站：只计入丢失数，不参与在站与核对统计
    if (st === 8) { s.lost++; return }
    if (st === 6) s.pending++
    if (st === 1 || st === 2) s.placed++
    if (st === 3 && withinWarranty(r)) s.picked++
    // 在站实物 = 此刻还在站点的件：公开 + 认领中 + 待归还
    if (st === 1 || st === 2 || st === 7) s.onSite++
    if (r.handInStatus === 1) s.checking++
    if (r.handInStatus === 2) s.checked++
  })
"""
t = t.replace(old_stats, new_stats)

# 5) activeList 排除丢失件
old_active = """const activeList = computed(() => {
  return inventory.value.filter(r => {
    if (isArchived(r)) return false
"""
assert t.count(old_active) == 1
new_active = """const activeList = computed(() => {
  return inventory.value.filter(r => {
    if (isArchived(r)) return false
    // 丢失件不在站，单独进「丢失物品」页签
    if (r.item.itemStatus === 8) return false
"""
t = t.replace(old_active, new_active)

# 6) 去掉 biz 筛选的 lost 分支
old_biz = """      if (filter.value.biz === 'lost' && st !== 8) return false\n"""
assert t.count(old_biz) == 1
t = t.replace(old_biz, "")

# 7) 新增 lostList 与页签标题
old_tag = """const bizTag = (row: InventoryRow) => {"""
assert t.count(old_tag) == 1
new_tag = """/** 丢失物品：实物已不在站，只在本页签处理「找回」与下架 */
const lostList = computed(() => inventory.value.filter(r => r.item.itemStatus === 8))
const lostTabLabel = computed(() => `丢失物品 (${lostList.value.length})`)

const bizTag = (row: InventoryRow) => {"""
t = t.replace(old_tag, new_tag)

# 8) 状态标签文案：丢失待查 → 丢失
old_lbl = """  if (st === 8) return { type: 'danger', text: '丢失待查' }\n"""
assert t.count(old_lbl) == 1
t = t.replace(old_lbl, """  if (st === 8) return { type: 'danger', text: '丢失' }\n""")

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost tab added')
