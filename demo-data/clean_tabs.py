# -*- coding: utf-8 -*-
"""清理测试遗留标签页：同一地址只保留最早的一个"""
import json
import urllib.request
from collections import defaultdict

CDP = 'http://127.0.0.1:9333'

with urllib.request.urlopen(CDP + '/json/list') as r:
    tabs = json.loads(r.read().decode('utf-8'))

pages = [t for t in tabs if t.get('type') == 'page']
print('清理前页面数:', len(pages), flush=True)

# 列表里越靠前越新；同一 URL 保留最后出现的（即最早打开的那个）
keep_ids = set()
seen = set()
for t in reversed(pages):
    u = t.get('url', '')
    if u in seen or u.startswith('about:'):
        continue
    seen.add(u)
    keep_ids.add(t['id'])

closed = 0
for t in pages:
    if t['id'] in keep_ids:
        continue
    try:
        req = urllib.request.Request(CDP + '/json/close/' + t['id'], method='PUT')
        with urllib.request.urlopen(req, timeout=8) as r:
            r.read()
        closed += 1
    except Exception as e:
        pass

with urllib.request.urlopen(CDP + '/json/list') as r:
    after = json.loads(r.read().decode('utf-8'))

left = [t for t in after if t.get('type') == 'page']
print('已关闭:', closed, '剩余页面:', len(left), flush=True)
for t in left:
    print('  保留', t.get('url'), flush=True)
