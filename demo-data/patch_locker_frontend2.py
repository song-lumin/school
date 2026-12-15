# -*- coding: utf-8 -*-
"""补：点位工作台柜号 + 详情页贵重标记"""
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


patch(FE + r"\views\PointAdminView.vue", [
    ("""                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
""",
     """                <div class="sub-text">{{ row.item.foundLocation }} · {{ formatTime(row.item.publishedAt) }}</div>
                <div v-if="row.item.isValuable === 1" class="sub-text locker-chip">
                  贵重 · 储物柜 {{ row.item.lockerNo || '未登记柜号' }}
                </div>
"""),
    (""".sub-text { font-size: 12px; color: #999; margin-top: 2px; }
""",
     """.sub-text { font-size: 12px; color: #999; margin-top: 2px; }
.locker-chip { color: #b06a1f; }
"""),
], 'point admin')

patch(FE + r"\views\ItemDetailView.vue", [
    ("""            <span v-if="item.perishable === 1" class="perish-chip">易腐品</span>
""",
     """            <span v-if="item.perishable === 1" class="perish-chip">易腐品</span>
            <span v-if="item.isValuable === 1" class="valuable-chip">贵重物品 · 储物柜保管</span>
"""),
], 'item detail')
