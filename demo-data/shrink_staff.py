# -*- coding: utf-8 -*-
"""压缩本轮重截的 staff 页面到 docs"""
import os
from PIL import Image

SRC = r'D:\codex\codex-data\schoollose\demo-data\shots'
DST = r'D:\codex\codex-data\schoollose\docs\系统汇报截图'
NAMES = ['04-sys-admin-disputes', '06-admin-dispute-list', '25-admin-users', '26-admin-credits',
         '27-admin-points', '28-admin-risk', '34-admin-reports', '35-admin-camera',
         '32-archive', '03-point-admin-overview', '12-point-dispute-tab']

for n in NAMES:
    p = os.path.join(SRC, n + '.png')
    im = Image.open(p).convert('RGB')
    if im.size[0] > 1600:
        im = im.resize((1600, round(im.size[1] * 1600 / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(DST, n + '.png'), 'PNG', optimize=True)
    print('OK', n, im.size)
