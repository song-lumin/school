# -*- coding: utf-8 -*-
"""申诉工单操作列放宽：一键结案与处置积分并排"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.status === 4 && row.siteDispose === 'LOST' ? 'danger' : DISPUTE_STATUS_MAP[row.status]?.type">
                  {{ row.status === 4 && row.siteDispose === 'LOST' ? '待确认丢失' : DISPUTE_STATUS_MAP[row.status]?.text }}
                </el-tag>
              </template>
            </el-table-column>"""
new = """            <el-table-column label="状态" width="118">
              <template #default="{ row }">
                <el-tag :type="row.status === 4 && row.siteDispose === 'LOST' ? 'danger' : DISPUTE_STATUS_MAP[row.status]?.type">
                  {{ row.status === 4 && row.siteDispose === 'LOST' ? '待确认丢失' : DISPUTE_STATUS_MAP[row.status]?.text }}
                </el-tag>
              </template>
            </el-table-column>"""
assert t.count(old) == 1
t = t.replace(old, new)

old2 = """            <el-table-column label="操作" width="110" fixed="right">
              <template #default="{ row }">
                <el-button
                  v-if="row.status === 4 && row.siteDispose === 'LOST'"
                  link
                  type="danger"
                  @click="confirmLostDirect(row)"
                >
                  确认丢失 · 结案
                </el-button>
                <el-button v-else-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>
                <el-button v-else link type="primary" @click="openHandleDialog(row)">处理</el-button>
                <el-button link type="warning" @click="openChat(row)">沟通</el-button>
                <el-tag v-if="row.status === 4" size="small" type="warning" style="margin-left:6px">待处置</el-tag>
                <el-tag v-else-if="row.status === 3" size="small" type="primary" style="margin-left:6px">待定责</el-tag>
              </template>
            </el-table-column>"""
new2 = """            <el-table-column label="操作" width="210" fixed="right">
              <template #default="{ row }">
                <el-button
                  v-if="row.status === 4 && row.siteDispose === 'LOST'"
                  link
                  type="danger"
                  @click="confirmLostDirect(row)"
                >
                  确认丢失 · 结案
                </el-button>
                <el-button v-else-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>
                <el-button v-else link type="primary" @click="openHandleDialog(row)">处理</el-button>
                <el-button link type="warning" @click="openChat(row)">沟通</el-button>
              </template>
            </el-table-column>"""
assert t.count(old2) == 1
t = t.replace(old2, new2)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
