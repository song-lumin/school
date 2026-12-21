# -*- coding: utf-8 -*-
"""工作台业务状态补全 作废/归档/超期/丢失"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue'
s = io.open(p, encoding='utf-8').read()

old = """  if (st === 3) return withinWarranty(row)
    ? { type: 'primary', text: '已领取(保障期内)' }
    : { type: 'info', text: '已领取(过保)' }
  return { type: 'info', text: '未知' }"""

new = """  if (st === 3) return withinWarranty(row)
    ? { type: 'primary', text: '已领取(保障期内)' }
    : { type: 'info', text: '已领取(过保)' }
  if (st === 0) return { type: 'info', text: '已作废' }
  if (st === 4) return { type: 'info', text: '已归档' }
  if (st === 5) return { type: 'info', text: '已超期' }
  if (st === 8) return { type: 'danger', text: '丢失待查' }
  return { type: 'info', text: '未知' }"""

assert old in s, 'bizTag tail not found'
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched bizTag')
