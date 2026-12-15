# -*- coding: utf-8 -*-
"""前端：管理员代审标识、代审前提示、我的认领说明"""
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
patch(FE + r"\types\index.ts", [(
    """  isValuable?: number | null
""",
    """  isValuable?: number | null
  /** 1 = 管理员代审（审核人不是发布人） */
  reviewedByAdmin?: number | null
""")], 'types')

# 2) 物品详情：管理员视图提示 + 代审标签
patch(FE + r"\views\ItemDetailView.vue", [
    ("""          <h2>{{ isMyItem ? '收到的认领申请' : '该物品的认领申请（管理员视图）' }}</h2>
""",
     """          <h2>{{ isMyItem ? '收到的认领申请' : '该物品的认领申请（管理员视图）' }}</h2>
          <div v-if="!isMyItem" class="proxy-note">
            管理员代审：点「同意」会先给发布人和站点各发一条提醒；代审单取件后不发认领积分（拾获 +3 照发）。
          </div>
"""),
    ("""              <el-tag size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
              </el-tag>
""",
     """              <el-tag size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
              </el-tag>
              <el-tag v-if="row.reviewedByAdmin === 1" size="small" type="warning" style="margin-left: 4px">代审</el-tag>
"""),
    (""".claims-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
""",
     """.claims-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 10px; }
.proxy-note { flex-basis: 100%; color: #8a6d3b; background: #fdf6e8; border: 1px solid #f2e0bd; padding: 6px 10px; font-size: 12px; line-height: 1.6; }
"""),
], 'item detail')

# 3) 认领列表：收到的申请 代审标签 + 我的认领 不发分说明
patch(FE + r"\views\ClaimListView.vue", [
    ("""                    <el-tag v-else size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                      {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
                    </el-tag>
""",
     """                    <el-tag v-else size="small" :type="CLAIM_STATUS_MAP[row.applyStatus]?.type || 'info'">
                      {{ CLAIM_STATUS_MAP[row.applyStatus]?.text || '未知' }}
                    </el-tag>
                    <el-tag v-if="row.reviewedByAdmin === 1" size="small" type="warning" style="margin-left: 4px">管理员代审</el-tag>
"""),
    ("""                    <div class="locker-tip">只发给你本人：到柜输入取件码即可开柜，取件后失效；柜号对不上先找站点负责人，别硬输。</div>
                  </div>
""",
     """                    <div class="locker-tip">只发给你本人：到柜输入取件码即可开柜，取件后失效；柜号对不上先找站点负责人，别硬输。</div>
                  </div>
                  <div v-if="row.reviewedByAdmin === 1" class="proxy-hint">
                    本单由管理员代审：取件完成后不发认领积分，拾获方奖励照常。
                  </div>
"""),
    (""".locker-tip { margin-top: 4px; color: #7d8a83; font-size: 12px; line-height: 1.6; }
""",
     """.locker-tip { margin-top: 4px; color: #7d8a83; font-size: 12px; line-height: 1.6; }
.proxy-hint { margin: 4px 0 2px; color: #8a6d3b; font-size: 12px; }
"""),
], 'claim list')

