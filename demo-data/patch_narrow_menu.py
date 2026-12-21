# -*- coding: utf-8 -*-
"""窄屏下顶部菜单改为换行显示，不再横向滚动导致点不中"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """@media (max-width: 1100px) {
  .header-content { flex-wrap: wrap; padding: 0 20px 8px; }
  .logo { min-height: 62px; }
  .header-right { margin-left: auto; }
  .header-menu { order: 3; flex-basis: 100%; overflow-x: auto; overflow-y: hidden; }
  .header-menu :deep(.el-menu) { width: max-content; }
  .header-menu :deep(.el-menu-item) { height: 42px; line-height: 42px; }
}"""

new = """/* 窄屏：菜单换行铺开，全部可见可点（原来横向滚动会把右侧菜单裁掉、点了没反应） */
@media (max-width: 1100px) {
  .header-content { flex-wrap: wrap; padding: 0 16px 6px; }
  .logo { min-height: 58px; }
  .header-right { margin-left: auto; }
  .header-menu { order: 3; flex-basis: 100%; overflow: visible; border-bottom: none; height: auto; }
  .header-menu :deep(.el-menu) { width: 100%; display: flex; flex-wrap: wrap; border-bottom: none;
    --el-menu-horizontal-height: auto; }
  .header-menu :deep(.el-menu-item) { height: 36px; line-height: 36px; padding: 0 12px;
    font-size: 12.5px; border-bottom: 2px solid transparent; }
  .header-menu :deep(.el-menu-item.is-active) { border-bottom-color: #26745c; }
  .header-menu :deep(.el-menu--horizontal) { overflow: visible; }
}"""

assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('narrow menu patched')
