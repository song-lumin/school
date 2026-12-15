# -*- coding: utf-8 -*-
"""把证书页的英文积分类型码换成人话"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\CertificateView.vue'
s = io.open(p, encoding='utf-8').read()

# 1) 模板：类型名走映射
old_tpl = '{{ type }}：{{ count }} 次'
new_tpl = '{{ statsLabel(type) }}：{{ count }} 次'
assert old_tpl in s, 'template line not found'
s = s.replace(old_tpl, new_tpl)

# 2) 脚本里插入映射函数
anchor = "const formatTime = (t?: string) => (t ? new Date(t).toLocaleString('zh-CN') : '')"
assert anchor in s, 'formatTime anchor not found'

func = anchor + """

const CREDIT_TYPE_LABELS: Record<string, string> = {
  CHECK_ISSUE: '站点核对',
  PICKUP_ISSUE: '领取奖励',
  FORWARD_REWARD: '转发推荐',
  MISCLAIM_COUNT: '误领计次',
  ROLLBACK: '纠纷回滚',
  ADMIN_ADJUST: '管理员调整',
  PENALTY: '违规扣分',
}

/** 把后端枚举码翻成中文，并标出加分/扣分 */
const statsLabel = (raw: string) => {
  const sign = raw.endsWith('+') ? '加' : raw.endsWith('-') ? '扣' : ''
  const code = raw.replace(/[+-]$/, '')
  const name = CREDIT_TYPE_LABELS[code] || code
  return sign ? `${name}（${sign}分）` : name
}"""

s = s.replace(anchor, func)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched CertificateView.vue')
