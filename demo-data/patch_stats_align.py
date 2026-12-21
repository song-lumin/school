# -*- coding: utf-8 -*-
"""把两边的统计口径改成可解释、且与清单一致：
点位页：在站实物数=公开+认领中+待归还（不再用相减的公式），卡片明确本站口径，丢失待查单独提示
管理工作台：每张卡片写明全校口径
"""
import io

V = r"D:\codex\codex-data\schoollose\frontend\src\views"


def patch(path, pairs):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    norm = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert norm.count(old) == 1, (path, norm.count(old), old[:70])
        norm = norm.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='').write(norm.replace('\n', '\r\n') if crlf else norm)
    print('OK', path.split('\\')[-1])


# ---------- PointAdminView ----------
patch(V + r"\PointAdminView.vue", [
# 1) 卡片副标题改成真实口径
('''<div class="stat-label">已投放</div><div class="stat-sub">含在站+已领待补</div>''',
 '''<div class="stat-label">已投放</div><div class="stat-sub">公开 + 认领中</div>'''),
('''<div class="stat-label">已领取</div><div class="stat-sub">失主已取走实物</div>''',
 '''<div class="stat-label">已领取</div><div class="stat-sub">保障期内 · 未核对完结</div>'''),
('''<div class="stat-label">在站实物数</div><div class="stat-sub">= 已投放 - 已领取</div>''',
 '''<div class="stat-label">在站实物数</div><div class="stat-sub">公开 + 认领中 + 待归还</div>'''),

# 2) 卡片区下方加口径说明
('''      </el-row>

      <el-tabs v-model="activeTab" @tab-change="onTabChange">''',
 '''      </el-row>
      <div class="stats-note">
        <span>以上六项都只统计「{{ selectedPointName }}」，与管理工作台「数据仪表盘」的全校数字不是同一范围。</span>
        <span v-if="stats.lost" class="stats-note-lost">另有 {{ stats.lost }} 件「丢失待查」在下方清单里等你收尾（业务状态筛「丢失待查」）。</span>
      </div>

      <el-tabs v-model="activeTab" @tab-change="onTabChange">'''),

# 3) isArchived 纳入已归档
('''const isArchived = (row: InventoryRow) => {
  const s = row.item.itemStatus
  if (s === 0 || s === 5) return true''',
 '''const isArchived = (row: InventoryRow) => {
  const s = row.item.itemStatus
  // 作废 / 超期 / 已归档 都不属于「在站」，进留档区看
  if (s === 0 || s === 4 || s === 5) return true'''),

# 4) stats：在站改真实计数，补丢失待查
('''const stats = computed(() => {
  const s = { pending: 0, placed: 0, picked: 0, onSite: 0, checking: 0, checked: 0 }
  inventory.value.forEach(r => {
    if (isArchived(r)) return
    const st = r.item.itemStatus
    if (st === 6) s.pending++
    if (st === 1 || st === 2) s.placed++
    if (st === 3 && withinWarranty(r)) s.picked++
    if (st === 1 || st === 2) s.onSite++
    if (r.handInStatus === 1) s.checking++
    if (r.handInStatus === 2) s.checked++
  })
  return s
})''',
 '''const stats = computed(() => {
  const s = { pending: 0, placed: 0, picked: 0, onSite: 0, checking: 0, checked: 0, lost: 0 }
  inventory.value.forEach(r => {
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
  return s
})

/** 当前站点名，用于卡片口径说明 */
const selectedPointName = computed(() =>
  myPoints.value.find(p => p.id === selectedPointId.value)?.name || '当前站点')'''),

# 5) 样式
('''.stat-physical { background: #f0f9eb; }''',
 '''.stat-physical { background: #f0f9eb; }
.stats-note { font-size: 12px; color: #8a9a91; line-height: 1.7; margin: 2px 0 10px; }
.stats-note-lost { display: block; color: #b4552c; margin-top: 2px; }'''),
])

# ---------- AdminView ----------
patch(V + r"\AdminView.vue", [
# 卡片加副标题渲染
('''          <el-card v-for="s in statCards" :key="s.label" class="stat-card">
            <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
          </el-card>''',
 '''          <el-card v-for="s in statCards" :key="s.label" class="stat-card">
            <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
            <div v-if="s.sub" class="stat-sub">{{ s.sub }}</div>
          </el-card>'''),

('''  return [
    { label: '物品总数', value: d.totalItems, color: '#409eff' },
    { label: '公开待认领', value: d.publicItems, color: '#67c23a' },
    { label: '成功领取', value: d.pickedUpItems, color: '#e6a23c' },
    { label: '注册用户', value: d.totalUsers, color: '#909399' },
    { label: '认领申请', value: d.totalClaims, color: '#f56c6c' },
    { label: '认领成功', value: d.successClaims, color: '#67c23a' }
  ]''',
 '''  return [
    { label: '物品总数', value: d.totalItems, color: '#409eff', sub: '全校 · 含作废/归档/超期' },
    { label: '公开待认领', value: d.publicItems, color: '#67c23a', sub: '全校 · 当前在架' },
    { label: '成功领取', value: d.pickedUpItems, color: '#e6a23c', sub: '全校累计 · 含已过保' },
    { label: '注册用户', value: d.totalUsers, color: '#909399', sub: '全校 · 含站点与系统管理员' },
    { label: '认领申请', value: d.totalClaims, color: '#f56c6c', sub: '全校累计提交' },
    { label: '认领成功', value: d.successClaims, color: '#67c23a', sub: '全校累计已取件' }
  ]'''),

# 仪表盘顶部口径说明
('''        <div class="stat-cards">''',
 '''        <el-alert type="info" :closable="false" style="margin-bottom:12px"
          title="本页是全校累计口径（含作废、归档、过保）。点位工作台的六张卡片只统计当前选中站点，并且只算仍需要在站处理的行，两边数字本来就不会相等 —— 对比时先看口径。" />
        <div class="stat-cards">'''),
])

print('ALL DONE')
