# -*- coding: utf-8 -*-
import io

# ---------- AdminView：重命名，避免与用户积分调整弹窗重名 ----------
P = r'D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue'
s = io.open(P, encoding='utf-8').read()

start = s.index('    <!-- 积分处置对话框：站点已给结论，系统只执行积分 -->')
end = s.index('    <!-- 举报处理对话框 -->', start)
block = s[start:end]
assert 'creditDialogVisible' in block
nblock = (block
          .replace('creditDialogVisible', 'disputeCreditVisible')
          .replace('creditForm', 'disputeCreditForm')
          .replace('submitCredit', 'submitDisputeCredit'))
s = s[:start] + nblock + s[end:]
print('admin dialog renamed')

# 操作列里的按钮
old_btn = '''                <el-button v-if="row.status === 4" link type="primary" @click="openCreditDialog(row)">
                  处置积分
                </el-button>'''
new_btn = '''                <el-button v-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>'''
assert old_btn in s
s = s.replace(old_btn, new_btn, 1)
print('admin button renamed')

# script 块
start2 = s.index('// 积分处置：站点已出结论（status=4）的工单，系统只执行积分')
end2 = s.index("    submitting.value = false\n  }\n}", start2) + len("    submitting.value = false\n  }\n}")
sblock = s[start2:end2]
assert 'const submitCredit' in sblock
nscript = (sblock
           .replace('creditDialogVisible', 'disputeCreditVisible')
           .replace('creditForm', 'disputeCreditForm')
           .replace('openCreditDialog', 'openDisputeCredit')
           .replace('submitCredit', 'submitDisputeCredit'))
s = s[:start2] + nscript + s[end2:]
print('admin script renamed')

io.open(P, 'w', encoding='utf-8', newline='').write(s)

# ---------- PointAdminView：模板内 map 隐式 any ----------
Q = r'D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue'
q = io.open(Q, encoding='utf-8').read()
old = '''<div>应回滚积分：{{ selectedVerdict.items.length ? selectedVerdict.items.map(i => CREDIT_ITEM_LABELS[i] || i).join('、') : '无需回滚' }}</div>'''
new = '''<div>应回滚积分：{{ selectedVerdictItemsText }}</div>'''
assert old in q
q = q.replace(old, new, 1)

old2 = '''const selectedVerdict = computed(() =>
  verdictOptions.value.find((o: any) => o.value === disputeVerdict.value) || null
)'''
new2 = '''const selectedVerdict = computed(() =>
  verdictOptions.value.find((o: any) => o.value === disputeVerdict.value) || null
)
const selectedVerdictItemsText = computed(() => {
  const opt = selectedVerdict.value
  if (!opt || !opt.items.length) return '无需回滚'
  return opt.items.map((i: string) => (CREDIT_ITEM_LABELS as any)[i] || i).join('、')
})'''
assert old2 in q
q = q.replace(old2, new2, 1)
io.open(Q, 'w', encoding='utf-8', newline='').write(q)
print('point admin items text computed')
