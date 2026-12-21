# -*- coding: utf-8 -*-
import io

# ---------- types/index.ts ----------
TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()

old_vo_tail = '''  /** 已超过 24h SLA 且仍未回填 */
  pointSlaOverdue?: boolean | null
}'''
new_vo_tail = '''  /** 已超过 24h SLA 且仍未回填 */
  pointSlaOverdue?: boolean | null
  /** 站点结案结论码 */
  siteVerdict?: string | null
  /** 站点结论中文说明 */
  siteVerdictText?: string | null
  /** 站点建议的物品处置 */
  siteDispose?: string | null
  /** 按结论推导的应回滚项（逗号分隔） */
  siteSuggestItems?: string | null
  /** 1 = 涉及站点责任/不可抗力，需系统复核 */
  needReview?: number | null
  /** 站点提交结论时间 */
  siteResolvedAt?: string | null
  /** 系统实际执行的回滚项 */
  creditActualItems?: string | null
  creditHandlerId?: number | null
  creditHandledAt?: string | null
}'''
assert old_vo_tail in t, 'DisputeVO 尾部锚点不存在'
t = t.replace(old_vo_tail, new_vo_tail, 1)

old_status = '''export const DISPUTE_STATUS_MAP: Record<number, { text: string; type: 'info' | 'success' | 'warning' | 'danger' | 'primary' }> = {
  0: { text: '未处理', type: 'warning' },
  1: { text: '已处理 · 通过', type: 'success' },
  2: { text: '已处理 · 驳回', type: 'danger' },
  3: { text: '处理中', type: 'primary' }
}'''
new_status = '''export const DISPUTE_STATUS_MAP: Record<number, { text: string; type: 'info' | 'success' | 'warning' | 'danger' | 'primary' }> = {
  0: { text: '未处理', type: 'warning' },
  1: { text: '已结案 · 通过', type: 'success' },
  2: { text: '已结案 · 驳回', type: 'danger' },
  3: { text: '处理中（等站点出结论）', type: 'primary' },
  4: { text: '待积分处置', type: 'warning' }
}

/** 站点可选结案结论：按纠纷类型锁定，避免出现「不符却选作废」这类矛盾组合 */
export interface DisputeVerdictOption {
  value: string
  label: string
  /** 物品去向：NONE 不动 / RETURNING 待归还 / VOIDED 作废归档 / LOST 丢失待查 */
  dispose: 'NONE' | 'RETURNING' | 'VOIDED' | 'LOST'
  /** 按该结论应回滚的积分项，仅用于提示与核对 */
  items: string[]
  /** 涉及站点自身责任或不可抗力，必须转系统复核 */
  needReview?: boolean
}

export const DISPUTE_VERDICT_OPTIONS: Record<string, DisputeVerdictOption[]> = {
  ITEM_MISMATCH: [
    { value: 'MISMATCH_TRUE', label: '误领成立（认领人拿错了别人的物品）', dispose: 'RETURNING', items: ['CLAIMER', 'FORWARD', 'PUBLISH_PICKUP'] },
    { value: 'REJECT', label: '申诉不成立（物品与描述一致）', dispose: 'NONE', items: [] }
  ],
  ITEM_DAMAGED: [
    { value: 'DAMAGE_CLAIMER', label: '损坏 · 认领人责任（取件后使用/搬运不当）', dispose: 'RETURNING', items: ['CLAIMER'] },
    { value: 'DAMAGE_PUBLISHER', label: '损坏 · 发布人责任（隐瞒破损或描述严重失实）', dispose: 'RETURNING', items: [] },
    { value: 'DAMAGE_SITE', label: '损坏 · 站点责任（保管或流转中损坏，需系统复核）', dispose: 'RETURNING', items: [], needReview: true },
    { value: 'DAMAGE_MAJEURE', label: '损坏 · 不可抗力（需系统复核）', dispose: 'RETURNING', items: [], needReview: true },
    { value: 'REJECT', label: '申诉不成立（物品完好）', dispose: 'NONE', items: [] }
  ],
  ITEM_NOT_FOUND: [
    { value: 'NF_FOUND', label: '实物还在站里（误报，继续正常取件）', dispose: 'NONE', items: [] },
    { value: 'NF_NOT_DELIVERED', label: '从未实际投放（虚假招领）', dispose: 'VOIDED', items: ['PUBLISH_PICKUP', 'FORWARD'] },
    { value: 'NF_STOLEN', label: '实物已被他人拿走', dispose: 'LOST', items: [] },
    { value: 'REJECT', label: '申诉不成立（实物已在当时交付）', dispose: 'NONE', items: [] }
  ],
  FALSE_CLAIM: [
    { value: 'FALSE_CLAIM_TRUE', label: '冒领成立（领取人并非失主）', dispose: 'RETURNING', items: ['CLAIMER', 'FORWARD', 'PUBLISH_PICKUP'] },
    { value: 'REJECT', label: '申诉不成立（核验一致，确为失主）', dispose: 'NONE', items: [] }
  ],
  OTHER: [
    { value: 'OTHER_TRUE', label: '其他纠纷成立（物品需作废归档）', dispose: 'VOIDED', items: ['CLAIMER', 'FORWARD', 'PUBLISH_CHECK', 'PUBLISH_PICKUP'] },
    { value: 'REJECT', label: '申诉不成立', dispose: 'NONE', items: [] }
  ]
}

/** 积分回滚项的中文标签，与后端 CLAIMER/FORWARD/PUBLISH_CHECK/PUBLISH_PICKUP 对齐 */
export const CREDIT_ITEM_LABELS: Record<string, string> = {
  CLAIMER: '认领方·认领分 +1',
  FORWARD: '转发方·转发分 +1',
  PUBLISH_CHECK: '招领方·投放分 +1',
  PUBLISH_PICKUP: '招领方·认领分 +3'
}

/** 物品处置中文 */
export const DISPOSE_LABELS: Record<string, string> = {
  NONE: '不动（保持当前状态）',
  RETURNING: '待归还（物品收回站点）',
  VOIDED: '作废归档（不再公开）',
  LOST: '丢失待查',
  PUBLIC: '重新公开'
}'''
assert old_status in t, 'DISPUTE_STATUS_MAP 锚点不存在'
t = t.replace(old_status, new_status, 1)

io.open(TP, 'w', encoding='utf-8', newline='').write(t)
print('types patched')

# ---------- api/index.ts ----------
AP = r'D:\codex\codex-data\schoollose\frontend\src\api\index.ts'
a = io.open(AP, encoding='utf-8').read()

old_pc = '''  /** 站点管理员：回填现场核验事实；传 outcome 表示当场给出结论，由系统直接结算积分 */
  pointCheck(id: number | string, note: string, outcome?: string) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/point-check`, outcome ? { note, outcome } : { note })
  },'''
new_pc = '''  /** 站点管理员：回填现场情况；传 verdict 表示当场给出结论（工单转「待积分处置」） */
  pointCheck(id: number | string, note: string, verdict?: string) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/point-check`, verdict ? { note, verdict } : { note })
  },

  /** 系统管理员：站点出结论后执行积分，EXECUTE 按结论 / ADJUST 按勾选项 / REJECT 打回站点 */
  applyCredit(id: number | string, data: { action: 'EXECUTE' | 'ADJUST' | 'REJECT'; rollbackItems?: string[]; itemDispose?: string; note: string }) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/credit-apply`, data)
  },'''
assert old_pc in a, 'pointCheck api 锚点不存在'
a = a.replace(old_pc, new_pc, 1)
io.open(AP, 'w', encoding='utf-8', newline='').write(a)
print('api patched')
