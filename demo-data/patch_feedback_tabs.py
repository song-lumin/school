# -*- coding: utf-8 -*-
"""FeedbackView 窄屏标签收紧，避免四个页签被箭头遮住点不中"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\FeedbackView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

add = """
/* 窄屏：标签收紧字号与间距，四个页签挤得下，不再被左右箭头盖住点不中 */
@media (max-width: 820px) {
  .feedback-container :deep(.el-tabs__item) { padding: 0 8px !important; font-size: 12px; height: 38px; line-height: 38px; }
  .feedback-container :deep(.el-tabs__header) { margin-bottom: 12px; }
}
@media (max-width: 480px) {
  .feedback-container :deep(.el-tabs__item) { padding: 0 5px !important; font-size: 11.5px; }
}
"""

if 'el-tabs__item' not in t:
    anchor = "</style>"
    assert t.count(anchor) == 1, t.count(anchor)
    t = t.replace(anchor, add + anchor)
    io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('feedback tabs patched')
else:
    print('already patched')
