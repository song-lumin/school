# -*- coding: utf-8 -*-
"""丢失管理操作列：未结案工单才给「处置积分」，已结案只显示状态"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """                <el-button v-if="row.disputeId" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else class="sub-meta">站点处理</span>
"""
assert t.count(old) == 1, t.count(old)
new = """                <el-button v-if="row.disputeId && [0, 3, 4].includes(row.disputeStatus)" size="small" type="primary" plain @click="gotoDispute(row.disputeId)">处置积分</el-button>
                <span v-else-if="row.disputeId" class="sub-meta">工单已结案</span>
                <span v-else class="sub-meta">站点处理</span>
"""
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost tab action refined')
