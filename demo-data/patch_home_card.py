# -*- coding: utf-8 -*-
"""首页卡片：图片铺满（保留错落高度设计）"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\HomeView.vue'
s = io.open(p, encoding='utf-8').read()

old_card = '.found-card { display: block; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'
new_card = '.found-card { display: block; width: 100%; box-sizing: border-box; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'
assert old_card in s
s = s.replace(old_card, new_card, 1)

old_img = '.found-visual .el-image, .found-visual :deep(.el-image__inner) { width: 100%; height: 100%; }'
new_img = '''.found-visual > .el-image { position: absolute; inset: 0; display: block; width: 100%; height: 100%; }
.found-visual > .el-image :deep(.el-image__inner) { display: block; width: 100%; height: 100%; object-fit: cover; }'''
assert old_img in s
s = s.replace(old_img, new_img, 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched HomeView.vue')
