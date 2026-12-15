# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java'
s = io.open(p, encoding='utf-8').read()
i = s.find('public String returnIn')
j = s.find('Long publisherId = item.getActualFounderId()', i)
print(s[j:j + 1800])
print('---- expire 相关 ----')
for line in s[i:i + 4000].split('\n'):
    if 'Expire' in line or 'expire' in line or 'publish' in line.lower():
        print(line.strip())
