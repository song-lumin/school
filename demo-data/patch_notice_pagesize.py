# -*- coding: utf-8 -*-
import io

VIEW = r'D:\codex\codex-data\schoollose\frontend\src\views\LostNoticeListView.vue'
with io.open(VIEW, encoding='utf-8') as f:
    s = f.read()
old = "  page: 1,\n  size: 10\n"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, "  page: 1,\n  size: 12\n")
with io.open(VIEW, 'w', encoding='utf-8', newline='') as f:
    f.write(s)
print('pageSize -> 12')
