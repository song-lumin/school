# -*- coding: utf-8 -*-
from PIL import Image

OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'
for n in ['demo_point_lost_list.png', 'demo_point_lost_confirm_dialog.png', 'demo_point_lost_recover_dialog.png']:
    im = Image.open(OUT + '\\' + n)
    w = 1400
    h = int(im.height * w / im.width)
    im.convert('RGB').resize((w, h), Image.LANCZOS).save(OUT + '\\' + n.replace('.png', '_z.png'))
    print('ok', n, im.size, '->', (w, h))
