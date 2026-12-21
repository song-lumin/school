# -*- coding: utf-8 -*-
"""验证工单新排序"""
import json
import time
import urllib.request

API = 'http://localhost/api'


def login(u, pw='123456'):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': pw}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


d = login('admin')
req = urllib.request.Request(API + '/disputes?page=1&size=10')
req.add_header('Authorization', 'Bearer ' + d['token'])
with urllib.request.urlopen(req) as r:
    res = json.loads(r.read().decode('utf-8'))
for x in res['data']['records']:
    print(x['id'], 'status=', x['status'], x['createdAt'][:16], (x.get('itemTitle') or '')[:14])
