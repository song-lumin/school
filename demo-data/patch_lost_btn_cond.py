# -*- coding: utf-8 -*-
"""已找回的件不再显示「标记找回」按钮；点位清单同理"""
import io, os

FROOT = r"D:\codex\codex-data\schoollose\frontend\src"


def patch(path, pairs):
    full = os.path.join(FROOT, path)
    raw = io.open(full, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, '%s anchor=%d' % (path, t.count(old))
        t = t.replace(old, new)
    io.open(full, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('patched', path)


patch(r"views\AdminView.vue", [(
    """                <template v-if="row.itemStatus === 8">""",
    """                <template v-if="row.itemStatus === 8 && !row.lostRecoveredAt">"""),
])

patch(r"views\PointAdminView.vue", [
    (
        """                <el-button v-if="row.item.itemStatus === 8" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·线下自取</el-button>""",
        """                <el-button v-if="row.item.itemStatus === 8 && !row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·线下自取</el-button>
                <span v-if="row.item.itemStatus === 8 && row.item.lostRecoveredAt" class="sub-text" style="margin-right:8px">已在丢失管理标为「已找回」</span>"""),
])
print('DONE')
