# -*- coding: utf-8 -*-
"""去掉消息中心的 margin-left:auto，让它紧跟最后一项导航"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue'
s = io.open(p, encoding='utf-8').read()

old = """.header-menu :deep(.menu-messages) {
  margin-left: auto;
}"""
new = """.header-menu :deep(.menu-messages) {
  margin-left: 0;
}"""
assert old in s, 'menu-messages rule not found'
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('margin-left removed')
