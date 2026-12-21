# -*- coding: utf-8 -*-
"""窄屏让菜单真正换行；消息中心项在窄屏隐藏（右上角铃铛仍在）"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """  .header-menu :deep(.el-menu) { width: 100%; display: flex; flex-wrap: wrap; border-bottom: none;
    --el-menu-horizontal-height: auto; }"""
new = """  .header-menu :deep(.el-menu) { width: 100%; display: flex; flex-wrap: wrap !important; border-bottom: none;
    --el-menu-horizontal-height: auto; }
  .header-menu :deep(.el-menu-item) { flex: 0 0 auto; }"""
assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)

# 窄屏隐藏「消息中心」文字项，给其余菜单腾出一行（右上角铃铛角标仍在）
old2 = """  .header-menu :deep(.el-menu-item.is-active) { border-bottom-color: #26745c; }"""
new2 = """  .header-menu :deep(.el-menu-item.is-active) { border-bottom-color: #26745c; }
  .header-menu :deep(.menu-messages) { display: none; }"""
assert t.count(old2) == 1, t.count(old2)
t = t.replace(old2, new2)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('wrap + hide messages patched')
