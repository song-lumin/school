# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(p, encoding='utf-8').read()

i = s.find('// 损坏件按规则表「转发不动」')
print(s[max(0, i - 500):i + 700])
