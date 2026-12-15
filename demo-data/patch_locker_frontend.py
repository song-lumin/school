# -*- coding: utf-8 -*-
"""前端：发布页储物柜开关、认领列表取件码、点位工作台柜号、详情页贵重标记、类型定义"""
import io

FE = r"D:\codex\codex-data\schoollose\frontend\src"


def load(p):
    raw = io.open(p, encoding='utf-8', newline='').read()
    return raw.replace('\r\n', '\n'), ('\r\n' in raw)


def save(p, t, crlf):
    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


def patch(path, pairs, label):
    t, crlf = load(path)
    for old, new in pairs:
        assert t.count(old) == 1, (label, t.count(old), old[:60])
        t = t.replace(old, new)
    save(path, t, crlf)
    print(label, 'ok')


# 1) 类型
patch(FE + r"\types\index.ts", [
    ("""  perishable: number
  itemStatus: number
""",
     """  perishable: number
  /** 1 = 贵重物品，实物在站点储物柜保管 */
  isValuable?: number
  /** 储物柜编号，未通过认领时不下发 */
  lockerNo?: string | null
  itemStatus: number
"""),
    ("""  perishable?: number
  actualFounderId?: number
}
""",
     """  perishable?: number
  /** 1 = 贵重物品（进储物柜） */
  isValuable?: number
  /** 储物柜编号（贵重物品填） */
  lockerNo?: string
  actualFounderId?: number
}
"""),
    ("""  dropPointLocation?: string
  dropPointAdminName?: string
""",
     """  dropPointLocation?: string
  dropPointAdminName?: string
  /** 贵重物品取件码，仅审核通过后可见 */
  pickupCode?: string | null
  lockerNo?: string | null
  isValuable?: number | null
"""),
], 'types')

# 2) 发布页：贵重物品开关 + 柜号
patch(FE + r"\views\ItemPublishView.vue", [
    ("""        <el-form-item label="易腐品">
          <el-switch v-model="form.perishable" :active-value="1" :inactive-value="0" />
          <span class="field-tip">易腐品会提示尽快投放</span>
        </el-form-item>
""",
     """        <el-form-item label="易腐品">
          <el-switch v-model="form.perishable" :active-value="1" :inactive-value="0" />
          <span class="field-tip">易腐品会提示尽快投放</span>
        </el-form-item>
        <el-form-item label="贵重物品">
          <el-switch v-model="form.isValuable" :active-value="1" :inactive-value="0" />
          <span class="field-tip">手机、证件、钱包等：实物放进站点储物柜，认领通过后只把取件码发给本人</span>
          <div v-if="form.isValuable === 1" class="locker-row">
            <el-input v-model="form.lockerNo" placeholder="储物柜编号，如 A-03" maxlength="20" style="width: 220px" />
            <span class="field-tip">站点现场柜号，填错失主开不了柜；不确定可留空，到站由负责人开柜</span>
          </div>
        </el-form-item>
"""),
    ("""  perishable: 0,
""",
     """  perishable: 0,
  isValuable: 0,
  lockerNo: '',
"""),
    ("""      perishable: form.perishable,
""",
     """      perishable: form.perishable,
      isValuable: form.isValuable,
      lockerNo: form.isValuable === 1 ? form.lockerNo || undefined : undefined,
"""),
    (""".field-tip.standalone { display: block; margin: 4px 0 0; }
""",
     """.field-tip.standalone { display: block; margin: 4px 0 0; }
.locker-row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 10px; }
"""),
], 'publish view')

# 3) 认领列表：待取件时显示取件码
patch(FE + r"\views\ClaimListView.vue", [
    ("""                  <div class="station-contact">
                    <span class="sc-point">
                      <el-icon><Location /></el-icon>
                      {{ row.dropPointName || '投放点' }}
                      <small v-if="row.dropPointLocation">（{{ row.dropPointLocation }}）</small>
                    </span>
""",
     """                  <div v-if="row.isValuable === 1 && row.pickupCode" class="locker-box">
                    <div class="locker-line">
                      <span class="locker-label">储物柜</span>
                      <b class="locker-no">{{ row.lockerNo || '到站由负责人开柜' }}</b>
                      <span class="locker-label">取件码</span>
                      <b class="locker-code">{{ row.pickupCode }}</b>
                    </div>
                    <div class="locker-tip">只发给你本人：到柜输入取件码即可开柜，取件后失效；柜号对不上先找站点负责人，别硬输。</div>
                  </div>
                  <div class="station-contact">
                    <span class="sc-point">
                      <el-icon><Location /></el-icon>
                      {{ row.dropPointName || '投放点' }}
                      <small v-if="row.dropPointLocation">（{{ row.dropPointLocation }}）</small>
                    </span>
"""),
    (""".item-hint.ok { color: #2e7d63; }
""",
     """.item-hint.ok { color: #2e7d63; }

.locker-box { margin: 8px 0 4px; padding: 8px 10px; background: #f4f9f6; border: 1px solid #cfe5da; }
.locker-line { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px; }
.locker-label { color: #7d8a83; font-size: 12px; }
.locker-no { color: #26332f; font-size: 15px; }
.locker-code { color: #1f7a52; font-size: 20px; letter-spacing: 3px; font-variant-numeric: tabular-nums; }
.locker-tip { margin-top: 4px; color: #7d8a83; font-size: 12px; line-height: 1.6; }
"""),
], 'claim list')

# 4) 点位工作台：在站/丢失列表物品名下显示柜号
patch(FE + r"\views\PointAdminView.vue", [
    ("""                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
""",
     """                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
                <div v-if="row.item.isValuable === 1" class="sub-text locker-chip">
                  贵重 · 储物柜 {{ row.item.lockerNo || '未登记柜号' }}
                </div>
"""),
    (""".sub-text { color: #909399; font-size: 12px; margin-top: 2px; }
""",
     """.sub-text { color: #909399; font-size: 12px; margin-top: 2px; }
.locker-chip { color: #b06a1f; }
"""),
], 'point admin')

# 5) 详情页：贵重标记
patch(FE + r"\views\ItemDetailView.vue", [
    ("""            <span v-if="item.perishable === 1" class="perish-chip">易腐品</span>
""",
     """            <span v-if="item.perishable === 1" class="perish-chip">易腐品</span>
            <span v-if="item.isValuable === 1" class="valuable-chip">贵重物品 · 储物柜保管</span>
"""),
], 'item detail')
