# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java'
s = io.open(p, encoding='utf-8').read()

for name in ['public String cancelPickup', 'public String pickup', 'public void pickup', 'cancelPickup(', 'pickup(']:
    i = s.find(name)
    print('%s -> %s' % (name, i))

i = s.find('cancelPickup(')
print('\n===== cancelPickup context =====')
print(s[max(0, i - 200):i + 2600])
