# -*- coding: utf-8 -*-
"""把新截图统一压到 1600 宽，输出到 docs/系统汇报截图"""
import os
from PIL import Image

SRC = r'D:\codex\codex-data\schoollose\demo-data\shots'
DST = r'D:\codex\codex-data\schoollose\docs\系统汇报截图'
NAMES = ['22-publish-form', '30-login', '31-lost-notices', '32-archive',
         '33-certificates', '34-admin-reports', '35-admin-camera']

os.makedirs(DST, exist_ok=True)
for n in NAMES:
    p = os.path.join(SRC, n + '.png')
    if not os.path.exists(p):
        print('MISSING', n, flush=True)
        continue
    im = Image.open(p).convert('RGB')
    w, h = im.size
    if w > 1600:
        im = im.resize((1600, round(h * 1600 / w)), Image.LANCZOS)
    im.save(os.path.join(DST, n + '.png'), 'PNG', optimize=True)
    print('OK', n, im.size, os.path.getsize(os.path.join(DST, n + '.png')) // 1024, 'KB', flush=True)
