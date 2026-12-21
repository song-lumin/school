# -*- coding: utf-8 -*-
"""修选择器：.header-menu 本身即 el-menu 元素，flex-wrap 必须直接写在它身上"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """  .header-menu { order: 3; flex-basis: 100%; overflow: visible; border-bottom: none; height: auto; }
  .header-menu :deep(.el-menu) { width: 100%; display: flex; flex-wrap: wrap !important; border-bottom: none;
    --el-menu-horizontal-height: auto; }
  .header-menu :deep(.el-menu-item) { flex: 0 0 auto; }"""

new = """  /* .header-menu 本身就是 el-menu 那个元素，wrap 要写在它自己身上（写后代选择器不生效） */
  .header-menu { order: 3; flex-basis: 100%; width: 100%; overflow: visible; border-bottom: none;
    height: auto; flex-wrap: wrap; }
  .header-menu :deep(.el-menu-item) { flex: 0 0 auto; }"""

assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('selector fixed')
