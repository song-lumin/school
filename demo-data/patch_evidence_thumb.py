# -*- coding: utf-8 -*-
import io

VIEW = r'D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue'
with io.open(VIEW, encoding='utf-8') as f:
    s = f.read()

old = """                  fit="cover"
                  style="width: 40px; height: 40px; border-radius: 3px"
                  preview-teleported
                >"""
new = """                  fit="cover"
                  style="width: 48px; height: 48px; border-radius: 3px; cursor: zoom-in"
                  preview-teleported
                >"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
with io.open(VIEW, 'w', encoding='utf-8', newline='') as f:
    f.write(s)
print('thumbnail -> 48px, cursor zoom-in')
