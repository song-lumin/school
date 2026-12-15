# -*- coding: utf-8 -*-
import io

# ---------- types：结论附带的固定处罚 ----------
TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()

t = t.replace('''  /** 涉及站点自身责任或不可抗力，必须转系统复核 */
  needReview?: boolean
}''', '''  /** 涉及站点自身责任或不可抗力，必须转系统复核 */
  needReview?: boolean
  /** 结论附带的固定处罚（不进回滚项，但要写进处置单） */
  extra?: string
}''', 1)

t = t.replace("""{ value: 'FALSE_CLAIM_TRUE', label: '冒领成立（领取人并非失主）', dispose: 'RETURNING', items: ['CLAIMER', 'FORWARD', 'PUBLISH_PICKUP'] }""",
              """{ value: 'FALSE_CLAIM_TRUE', label: '冒领成立（领取人并非失主）', dispose: 'RETURNING', items: ['CLAIMER', 'FORWARD', 'PUBLISH_PICKUP'], extra: '另按规则扣认领人 5 分、计 1 次误领' }""", 1)
t = t.replace("""{ value: 'DAMAGE_PUBLISHER', label: '损坏 · 发布人责任（隐瞒破损或描述严重失实）', dispose: 'RETURNING', items: [] }""",
              """{ value: 'DAMAGE_PUBLISHER', label: '损坏 · 发布人责任（隐瞒破损或描述严重失实）', dispose: 'RETURNING', items: [], extra: '另按规则扣发布人 2 分' }""", 1)
t = t.replace("""{ value: 'NF_NOT_DELIVERED', label: '从未实际投放（虚假招领）', dispose: 'VOIDED', items: ['PUBLISH_PICKUP', 'FORWARD'] }""",
              """{ value: 'NF_NOT_DELIVERED', label: '从未实际投放（虚假招领）', dispose: 'VOIDED', items: ['PUBLISH_PICKUP', 'FORWARD'], extra: '另按规则扣发布人 2 分' }""", 1)

assert 'extra?' in t and 'FALSE_CLAIM_TRUE' in t and "extra: '另按规则扣发布人 2 分'" in t
io.open(TP, 'w', encoding='utf-8', newline='').write(t)
print('types extra added')

# ---------- PointAdminView：弹窗显示附加处罚 ----------
PP = r'D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue'
p = io.open(PP, encoding='utf-8').read()
old = '''        <div v-if="selectedVerdict.value === 'REJECT'">申诉不成立：物品状态与积分均不变，本单直接结案</div>'''
new = '''        <div v-if="selectedVerdict.extra">附加处罚：{{ selectedVerdict.extra }}</div>
        <div v-if="selectedVerdict.value === 'REJECT'">申诉不成立：物品状态与积分均不变，本单直接结案</div>'''
assert old in p
p = p.replace(old, new, 1)
io.open(PP, 'w', encoding='utf-8', newline='').write(p)
print('point dialog extra')

# ---------- AdminView：处置单显示附加处罚 ----------
AP = r'D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue'
a = io.open(AP, encoding='utf-8').read()

a = a.replace("import { DISPUTE_TYPE_MAP, DISPUTE_STATUS_MAP, REPORT_TYPE_MAP, REPORT_STATUS_MAP, CREDIT_ITEM_LABELS, DISPOSE_LABELS } from '@/types'",
              "import { DISPUTE_TYPE_MAP, DISPUTE_STATUS_MAP, REPORT_TYPE_MAP, REPORT_STATUS_MAP, CREDIT_ITEM_LABELS, DISPOSE_LABELS, DISPUTE_VERDICT_OPTIONS } from '@/types'", 1)

a = a.replace('''        <el-descriptions-item label="站点建议回滚" :span="2">
          {{ handling.siteSuggestItems
            ? handling.siteSuggestItems.split(',').map(i => CREDIT_ITEM_LABELS[i] || i).join('、')
            : '无需回滚' }}
        </el-descriptions-item>''',
'''        <el-descriptions-item label="站点建议回滚" :span="2">
          {{ handling.siteSuggestItems
            ? handling.siteSuggestItems.split(',').map(i => CREDIT_ITEM_LABELS[i] || i).join('、')
            : '无需回滚' }}
          <div v-if="creditExtraPunish" class="form-hint">附加处罚：{{ creditExtraPunish }}（执行时一并生效）</div>
        </el-descriptions-item>''', 1)

a = a.replace('''const openDisputeCredit = (row: DisputeVO) => {''',
'''/** 结论附带的固定处罚，直接从选项表取，避免前后端口径漂移 */
const creditExtraPunish = computed(() => {
  const t = handling.value?.disputeType || ''
  const v = handling.value?.siteVerdict || ''
  const opts = (DISPUTE_VERDICT_OPTIONS as any)[t] || []
  const hit = opts.find((o: any) => o.value === v)
  return (hit && hit.extra) || ''
})

const openDisputeCredit = (row: DisputeVO) => {''', 1)

assert 'creditExtraPunish' in a and 'DISPUTE_VERDICT_OPTIONS' in a
io.open(AP, 'w', encoding='utf-8', newline='').write(a)
print('admin view extra punish')
