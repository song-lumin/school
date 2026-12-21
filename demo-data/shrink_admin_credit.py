# -*- coding: utf-8 -*-
from PIL import Image

OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'
for n in ['demo_admin_point_dispute_credit', 'demo_admin_credit_dialog_no_rollback']:
    p = OUT + '\\' + n + '.png'
    im = Image.open(p)
    im.convert('RGB').resize((1400, int(im.height * 1400 / im.width)), Image.LANCZOS).save(OUT + '\\' + n + '_z.png')
    print('ok', n, im.size)
