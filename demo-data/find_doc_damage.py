# -*- coding: utf-8 -*-
import io
import re

DOC = r'D:\codex\codex-data\schoollose\设计说明-纠纷两段处置与积分执行.md'
s = io.open(DOC, encoding='utf-8').read()
for kw in ['损坏', '待归还', '入库作废']:
    for m in re.finditer(kw, s):
        line = s[:m.start()].count('\n') + 1
        ctx = s[max(0, s.rfind('\n', 0, m.start()) + 1):s.find('\n', m.start())]
        print('L%d %s' % (line, ctx.strip()[:150]))
