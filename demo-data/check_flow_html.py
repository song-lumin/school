# -*- coding: utf-8 -*-
import io, re

p = r'D:\codex\codex-data\schoollose\流程图-按角色泳道长图.html'
s = io.open(p, encoding='utf-8').read()
print('stages', s.count('<div class="stage"'))
print('cells', len(re.findall(r'<div class="cell b[1-5]"', s)))
print('headers', s.count('<div class="hcell'))
print('open div', s.count('<div'), 'close div', s.count('</div>'))
print('title count', s.count('<title>'))
for kw in ['待积分处置', '三次反馈', '不重判事实', '站点不得判自己责任']:
    print(kw, s.count(kw))
