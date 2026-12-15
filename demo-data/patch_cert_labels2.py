# -*- coding: utf-8 -*-
"""误领计次是 0 分凭证，不标加/扣"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\CertificateView.vue'
s = io.open(p, encoding='utf-8').read()

old = """const statsLabel = (raw: string) => {
  const sign = raw.endsWith('+') ? '加' : raw.endsWith('-') ? '扣' : ''
  const code = raw.replace(/[+-]$/, '')
  const name = CREDIT_TYPE_LABELS[code] || code
  return sign ? `${name}（${sign}分）` : name
}"""

new = """const statsLabel = (raw: string) => {
  const code = raw.replace(/[+-]$/, '')
  const name = CREDIT_TYPE_LABELS[code] || code
  // 误领计次只是 0 分留痕，不带加/扣
  if (code === 'MISCLAIM_COUNT') return name
  const sign = raw.endsWith('+') ? '加' : raw.endsWith('-') ? '扣' : ''
  return sign ? `${name}（${sign}分）` : name
}"""

assert old in s, 'statsLabel block not found'
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched statsLabel')
