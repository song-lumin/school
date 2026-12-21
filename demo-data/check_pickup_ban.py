# -*- coding: utf-8 -*-
import io, os, re

BASE = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound'

# 1) pickup 是否作废其余锁定单
p = os.path.join(BASE, 'service', 'impl', 'ClaimServiceImpl.java')
s = io.open(p, encoding='utf-8').read()
for m in re.finditer('public (ClaimApplyVO|com\\.school\\.lostfound\\.vo\\.ClaimApplyVO|\\S+) pickup', s):
    i = m.start()
    print('--- pickup impl @', i)
    print(s[i:i + 1600])
    break

# 2) 封号是否作废该用户物品
print('\n=== ban / 封号 ===')
for root, dirs, files in os.walk(BASE):
    for f in files:
        if not f.endswith('.java'):
            continue
        fp = os.path.join(root, f)
        text = io.open(fp, encoding='utf-8').read()
        if 'banUser' in text or '封停' in text or '封号' in text:
            for kw in ['banUser', 'BANNED', '封停']:
                if kw in text:
                    print(f, '->', kw, text.count(kw))
