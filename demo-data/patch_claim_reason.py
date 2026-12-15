# -*- coding: utf-8 -*-
"""我的认领：驳回时把原因显示出来（丢失终止这类要能看懂）"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
norm = raw.replace('\r\n', '\n')

old = '''              <el-alert v-else-if="row.applyStatus === 1" type="info" :closable="false" style="margin-bottom: 6px">
                已领取成功'''
new = '''              <el-alert v-else-if="row.applyStatus === 2" type="error" :closable="false" style="margin-bottom: 6px">
                本次申请未通过：{{ row.rejectReason || '站点未通过本次认领' }}
                <div v-if="row.rejectReason && row.rejectReason.includes('物品丢失')" style="margin-top: 4px; color: #606266">
                  物品丢失不是你的责任；若站点找回并重新公开，你可以再次提交申请。
                </div>
              </el-alert>
              <el-alert v-else-if="row.applyStatus === 1" type="info" :closable="false" style="margin-bottom: 6px">
                已领取成功'''

assert norm.count(old) == 1, norm.count(old)
norm = norm.replace(old, new)
out = norm.replace('\n', '\r\n') if crlf else norm
io.open(p, 'w', encoding='utf-8', newline='').write(out)
print('OK ClaimListView.vue crlf=', crlf)
