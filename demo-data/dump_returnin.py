# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java'
s = io.open(p, encoding='utf-8').read()
i = s.find('public String returnIn')
if i < 0:
    i = s.find('returnIn(')
print(s[i:i + 2600])
