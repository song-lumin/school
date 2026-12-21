# -*- coding: utf-8 -*-
"""窄屏菜单：字号/行高/间距还原成原值，消息中心恢复显示，仅保留换行避免裁切"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 菜单项尺寸回到原始（原: 高 42px / 字号 13px / 左右 13px）
old = """  .header-menu :deep(.el-menu-item) { height: 36px; line-height: 36px; padding: 0 12px;
    font-size: 12.5px; border-bottom: 2px solid transparent; }"""
new = """  .header-menu :deep(.el-menu-item) { height: 42px; line-height: 42px; padding: 0 13px;
    font-size: 13px; border-bottom: 2px solid transparent; }"""
assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)

# 2) 不再隐藏消息中心
old2 = """  .header-menu :deep(.menu-messages) { display: none; }"""
assert t.count(old2) == 1, t.count(old2)
t = t.replace(old2, "")

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('size restored to original, wrap kept')
