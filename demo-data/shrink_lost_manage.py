# -*- coding: utf-8 -*-
from PIL import Image

OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'
for n in ['demo_lost_disputes', 'demo_lost_manage_pending', 'demo_lost_manage_recovered',
          'demo_lost_confirm_dialog', 'demo_lost_confirmed']:
    im = Image.open(OUT + '\\' + n + '.png')
    im.convert('RGB').resize((1400, int(im.height * 1400 / im.width)), Image.LANCZOS).save(OUT + '\\' + n + '_z.png')
    print('ok', n)
