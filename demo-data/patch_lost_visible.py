# -*- coding: utf-8 -*-
"""① 点位丢失页显示判丢时间；② 我的认领申请显示物品丢失/找回状态"""
import io


def read(p):
    raw = io.open(p, encoding='utf-8', newline='').read()
    return raw, '\r\n' in raw


def write(p, t, crlf):
    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


# ---------- ① 点位工作台：丢失页签物品列显示「判丢」时间（只改丢失页签那一处） ----------
p1 = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw, crlf = read(p1)
t = raw.replace('\r\n', '\n')
old = """                <router-link :to="`/items/${row.item.id}`" class="item-link">{{ row.item.title }}</router-link>
                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
"""
assert t.count(old) == 2, t.count(old)
new = """                <router-link :to="`/items/${row.item.id}`" class="item-link">{{ row.item.title }}</router-link>
                <div class="sub-text">{{ row.item.foundLocation }}<template v-if="row.item.lostAt"> · 判丢 {{ formatTime(row.item.lostAt) }}</template></div>
"""
anchor = '<el-tab-pane :label="lostTabLabel" name="lost">'
idx = t.index(anchor)
pos = t.find(old, idx)
assert pos > 0
t = t[:pos] + new + t[pos + len(old):]
write(p1, t, crlf)
print('① point lostAt ok')

# ---------- ② 后端：认领单带物品丢失状态 ----------
p2 = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\vo\ClaimApplyVO.java"
raw, crlf = read(p2)
t = raw.replace('\r\n', '\n')
old = """    private LocalDateTime createdAt;
"""
assert t.count(old) == 1, ('p2', t.count(old))
new = """    private LocalDateTime createdAt;
    /** 物品自身状态：8=丢失；找到后带找回时间，便于失主在「我的认领」直接看到 */
    private Integer itemStatus;
    private LocalDateTime itemLostAt;
    private LocalDateTime itemLostRecoveredAt;
"""
t = t.replace(old, new)
write(p2, t, crlf)
print('② vo ok')

p3 = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java"
raw, crlf = read(p3)
t = raw.replace('\r\n', '\n')

old = """                    ClaimApplyVO vo = ClaimApplyVO.fromEntity(
                            apply,
                            item != null ? item.getTitle() : null,
                            item != null ? item.getClaimQuestion() : null,
                            claimerNames.get(apply.getClaimerId()));
"""
assert t.count(old) == 1, ('p3-list', t.count(old))
new = """                    ClaimApplyVO vo = ClaimApplyVO.fromEntity(
                            apply,
                            item != null ? item.getTitle() : null,
                            item != null ? item.getClaimQuestion() : null,
                            claimerNames.get(apply.getClaimerId()));
                    if (item != null) {
                        vo.setItemStatus(item.getItemStatus());
                        vo.setItemLostAt(item.getLostAt());
                        vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
                    }
"""
t = t.replace(old, new)

old2 = """        if (item != null && item.getDropPointId() != null) {
            DropPoint point = dropPointMapper.selectById(item.getDropPointId());"""
assert t.count(old2) == 1, ('p3-single', t.count(old2))
new2 = """        if (item != null) {
            vo.setItemStatus(item.getItemStatus());
            vo.setItemLostAt(item.getLostAt());
            vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
        }
        if (item != null && item.getDropPointId() != null) {
            DropPoint point = dropPointMapper.selectById(item.getDropPointId());"""
t = t.replace(old2, new2)
write(p3, t, crlf)
print('② impl ok')

# ---------- ② 前端 types ----------
p4 = r"D:\codex\codex-data\schoollose\frontend\src\types\index.ts"
raw, crlf = read(p4)
t = raw.replace('\r\n', '\n')
marker = """  confidenceReason?: string
"""
assert t.count(marker) == 1, ('p4', t.count(marker))
new = marker + """  /** 物品自身状态（8=丢失；找回后带 itemLostRecoveredAt） */
  itemStatus?: number
  itemLostAt?: string
  itemLostRecoveredAt?: string
"""
t = t.replace(marker, new)
write(p4, t, crlf)
print('② types ok')

# ---------- ② 前端我的认领 ----------
p5 = r"D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue"
raw, crlf = read(p5)
t = raw.replace('\r\n', '\n')
old = """          <el-table-column prop="itemTitle" label="物品" min-width="150" show-overflow-tooltip>
            <template #default="{ row }">
              <el-link type="primary" @click="$router.push(`/items/${row.itemId}`)">
                {{ row.itemTitle }}
              </el-link>
            </template>
"""
assert t.count(old) == 1, ('p5', t.count(old))
new = """          <el-table-column prop="itemTitle" label="物品" min-width="150" show-overflow-tooltip>
            <template #default="{ row }">
              <el-link type="primary" @click="$router.push(`/items/${row.itemId}`)">
                {{ row.itemTitle }}
              </el-link>
              <div v-if="row.itemLostRecoveredAt" class="item-hint ok">
                已找回 · {{ formatTime(row.itemLostRecoveredAt) }}，请线下到站取件
              </div>
              <div v-else-if="row.itemStatus === 8" class="item-hint">
                该件已判丢失<template v-if="row.itemLostAt"> · {{ formatTime(row.itemLostAt) }}</template>，找回后站点会通知你
              </div>
            </template>
"""
t = t.replace(old, new)

old2 = """.answer-review { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; }
"""
assert t.count(old2) == 1, ('p5-css', t.count(old2))
new2 = """.item-hint { font-size: 12px; color: #c46a2a; margin-top: 2px; }
.item-hint.ok { color: #2e7d63; }
.answer-review { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; }
"""
t = t.replace(old2, new2)
write(p5, t, crlf)
print('② claim view ok')
