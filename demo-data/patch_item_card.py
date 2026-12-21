# -*- coding: utf-8 -*-
"""修失物招领列表：图片铺满卡片、卡片等高、长描述不撑高"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\ItemListView.vue'
s = io.open(p, encoding='utf-8').read()

old_grid = '.item-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 17px; align-items: start; }'
new_grid = '.item-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 17px; align-items: stretch; }'
assert old_grid in s, 'grid css not found'
s = s.replace(old_grid, new_grid, 1)

old_card = '.found-card { display: block; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'
new_card = '.card-wrap { display: flex; }\n.found-card { display: flex; flex-direction: column; width: 100%; height: 100%; box-sizing: border-box; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'
assert old_card in s, 'found-card css not found'
s = s.replace(old_card, new_card, 1)

old_visual = '.found-visual { position: relative; display: grid; place-items: center; height: 190px; overflow: hidden; }\n.found-visual .el-image, .found-visual :deep(.el-image__inner) { width: 100%; height: 100%; transition: transform .35s ease; }'
new_visual = '''.found-visual { position: relative; display: grid; place-items: center; flex: 0 0 190px; height: 190px; overflow: hidden; }
/* 图片铺满卡片固定框：宽图窄图都按 cover 裁切，避免每张卡片留白宽度不一 */
.found-visual > .el-image { position: absolute; inset: 0; display: block; width: 100%; height: 100%; }
.found-visual > .el-image :deep(.el-image__inner) { display: block; width: 100%; height: 100%; object-fit: cover; transition: transform .35s ease; }'''
assert old_visual in s, 'found-visual css not found'
s = s.replace(old_visual, new_visual, 1)

old_copy = '.found-card-copy { display: flex; flex-direction: column; gap: 7px; padding: 13px 14px 15px; }'
new_copy = '.found-card-copy { display: flex; flex: 1 1 auto; flex-direction: column; gap: 7px; padding: 13px 14px 15px; }'
assert old_copy in s, 'found-card-copy css not found'
s = s.replace(old_copy, new_copy, 1)

old_meta = '.found-meta { color: #9aa69f; font-size: 12px; }'
new_meta = '.found-meta { overflow: hidden; color: #9aa69f; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }'
assert old_meta in s, 'found-meta css not found'
s = s.replace(old_meta, new_meta, 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched ItemListView.vue')
