# -*- coding: utf-8 -*-
import io, re

BASE = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound'

targets = {
    'handleItemNotFound': (BASE + r'\service\impl\DisputeServiceImpl.java', 'private void handleItemNotFound'),
    'cancelPickup': (BASE + r'\service\impl\ClaimServiceImpl.java', 'public '),
    'pickupLockOthers': (BASE + r'\service\impl\ClaimServiceImpl.java', 'LOCKED'),
}

p = BASE + r'\service\impl\DisputeServiceImpl.java'
s = io.open(p, encoding='utf-8').read()
i = s.find('private void handleItemNotFound')
j = s.find('\n    private ', i + 10)
print('===== handleItemNotFound =====')
print(s[i:j][:3200])

p2 = BASE + r'\service\impl\ClaimServiceImpl.java'
s2 = io.open(p2, encoding='utf-8').read()
for kw in ['cancelPickup', 'confirmPickup', 'pickup(']:
    i2 = s2.find(kw)
    print('\n===== %s @ %s =====' % (kw, i2))
