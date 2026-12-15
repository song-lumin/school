# -*- coding: utf-8 -*-
"""把截图统一压成宽 1600 的标准 PNG，输出到 docs/系统汇报截图"""
import glob
import os
from PIL import Image

SRC = r'D:\codex\codex-data\schoollose\demo-data\shots'
DST = r'D:\codex\codex-data\schoollose\docs\系统汇报截图'
os.makedirs(DST, exist_ok=True)

for p in sorted(glob.glob(os.path.join(SRC, '*.png'))):
    name = os.path.basename(p)
    im = Image.open(p).convert('RGB')
    w, h = im.size
    if w > 1600:
        im = im.resize((1600, round(h * 1600 / w)), Image.LANCZOS)
    out = os.path.join(DST, name)
    im.save(out, 'PNG', optimize=True)
    print(name, im.size, os.path.getsize(out) // 1024, 'KB')
