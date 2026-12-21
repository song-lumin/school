# -*- coding: utf-8 -*-
"""修寻物启事卡片：图片溢出卡片、卡片宽度内缩、多图角标"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LostNoticeListView.vue'
s = io.open(p, encoding='utf-8').read()

# ---------- 1) 模板：多图角标 ----------
old_tpl = '''              <span class="visual-category">{{ notice.category }}</span>'''
new_tpl = '''              <span v-if="(notice.images?.length || 0) > 1" class="visual-count">共 {{ notice.images!.length }} 张</span>
              <span class="visual-category">{{ notice.category }}</span>'''
assert old_tpl in s, 'category span not found'
s = s.replace(old_tpl, new_tpl, 1)

# ---------- 2) CSS：卡片与图片区加固 ----------
old_css = '''.notice-card { display: block; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'''
new_css = '''.notice-card { display: block; width: 100%; box-sizing: border-box; overflow: hidden; padding: 0; border: 0; background: #fff; color: inherit; text-align: left; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease; }'''
assert old_css in s, 'notice-card css not found'
s = s.replace(old_css, new_css, 1)

old_visual = '''.notice-visual { position: relative; display: grid; place-items: center; height: 170px; overflow: hidden; }
.notice-visual .el-image, .notice-visual :deep(.el-image__inner) { width: 100%; height: 100%; transition: transform .35s ease; }'''

new_visual = '''.notice-visual { position: relative; display: grid; place-items: center; height: 170px; overflow: hidden; }
/* 图片按原始比例铺满卡片：绝对定位 + object-fit，避免宽图撑破卡片盖住右邻 */
.notice-visual > .el-image { position: absolute; inset: 0; display: block; width: 100%; height: 100%; }
.notice-visual > .el-image :deep(.el-image__inner) { display: block; width: 100%; height: 100%; object-fit: cover; transition: transform .35s ease; }'''
assert old_visual in s, 'notice-visual css not found'
s = s.replace(old_visual, new_visual, 1)

# 角标样式（跟在分类角标后面）
old_badge = '''.visual-category { position: absolute; right: 11px; bottom: 10px; padding: 5px 9px; background: rgb(255 255 255 / 90%); color: #43564b; font-size: 11px; }'''
new_badge = old_badge + '''
.visual-count { position: absolute; left: 11px; bottom: 10px; padding: 4px 8px; background: rgb(35 58 47 / 72%); color: #fff; font-size: 11px; letter-spacing: .02em; }'''
assert old_badge in s, 'visual-category css not found'
s = s.replace(old_badge, new_badge, 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched LostNoticeListView.vue')
