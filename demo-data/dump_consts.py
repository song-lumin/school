# -*- coding: utf-8 -*-
import io, re
p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(p, encoding='utf-8').read()
pat = r'public static final String (TYPE_\w+|VERDICT_\w+|FAULT_\w+) = "([^"]+)"'
for m in re.finditer(pat, s):
    print(m.group(1), '=', m.group(2))
