# -*- coding: utf-8 -*-
"""修正发布页两处与「待投放后公开」相矛盾的文案"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\ItemPublishView.vue'
s = io.open(p, encoding='utf-8').read()

old1 = '发布后招领立即公开，请尽快将物品送到该投放点，失主到站点认领。'
new1 = '发布后先进入「待投放」，物品送达该投放点、站点核对在架后招领才公开，失主到站点认领。'

old2 = '发布成功后，招领立即公开，请尽快将物品送到所选投放点。'
new2 = '发布成功后先进入「待投放」，站点核对在架后才公开，请尽快把物品送到所选投放点。'

for old, new in ((old1, new1), (old2, new2)):
    if old in s:
        s = s.replace(old, new)
        print('replaced:', old[:18], '->', new[:18])
    else:
        print('NOT FOUND:', old[:18])

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('done')
