# -*- coding: utf-8 -*-
from PIL import Image

OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'
im = Image.open(OUT + r'\demo_point_lost_list.png')
# 原图 2880 宽，裁第 2 行标题附近（1400 缩放图坐标 x 30-500,y 530-580 -> 原图 ×2 约 2.057）
sc = im.width / 1400.0
box = (int(30 * sc), int(520 * sc), int(760 * sc), int(580 * sc))
im.crop(box).resize((int((box[2] - box[0]) * 1.4), int((box[3] - box[1]) * 1.4)), Image.LANCZOS).save(OUT + r'\crop_row21.png')
print('crop ok', box)
