# -*- coding: utf-8 -*-
"""进一步清理：只保留用户实际在用的几个页面"""
import json
import urllib.request

CDP = 'http://127.0.0.1:9333'
KEEP = ('http://localhost/items', 'http://localhost/feedback', 'http://localhost/home')

with urllib.request.urlopen(CDP + '/json/list') as r:
    tabs = json.loads(r.read().decode('utf-8'))

pages = [t for t in tabs if t.get('type') == 'page']
closed = 0
for t in pages:
    if t.get('url') in KEEP:
        continue
    try:
        req = urllib.request.Request(CDP + '/json/close/' + t['id'], method='PUT')
        with urllib.request.urlopen(req, timeout=8) as r:
            r.read()
        closed += 1
    except Exception:
        pass

with urllib.request.urlopen(CDP + '/json/list') as r:
    after = json.loads(r.read().decode('utf-8'))
left = [t for t in after if t.get('type') == 'page']
print('再关闭:', closed, '剩余:', len(left), flush=True)
for t in left:
    print('  保留', t.get('url'), flush=True)
