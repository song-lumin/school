# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(p, encoding='utf-8').read()

i = s.find('private List<String> siteSuggestItemsOf')
if i < 0:
    i = s.find('siteSuggestItemsOf(String type')
j = s.find('private ', i + 20)
print('=== siteSuggestItemsOf ===')
print(s[i:j])
