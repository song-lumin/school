# -*- coding: utf-8 -*-
"""给寻物启事补 status=3（管理员下架）的映射与配色"""
import io

TYPES = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
VIEW = r'D:\codex\codex-data\schoollose\frontend\src\views\LostNoticeListView.vue'


def patch(path, old, new):
    with io.open(path, encoding='utf-8') as f:
        s = f.read()
    assert s.count(old) == 1, (path, s.count(old))
    s = s.replace(old, new)
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    print('patched', path)


patch(TYPES,
      "  2: { text: '已关闭', type: 'info' }\n}",
      "  2: { text: '已关闭', type: 'info' },\n  3: { text: '已下架', type: 'danger' }\n}")

patch(VIEW,
      ".visual-status[data-status='2'] { background: rgb(120 132 124 / 88%); }",
      ".visual-status[data-status='2'] { background: rgb(120 132 124 / 88%); }\n"
      ".visual-status[data-status='3'] { background: rgb(158 92 78 / 92%); }")
