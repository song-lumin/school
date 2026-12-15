# -*- coding: utf-8 -*-
"""续测：重复标记 409 + 工单 5 积分处置结案"""
import json
import urllib.error
import urllib.request

API = 'http://localhost/api'


def call(method, path, token=None, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return {'http': e.code, 'body': json.loads(e.read().decode('utf-8'))}


adm = call('POST', '/auth/login', body={'username': 'admin', 'password': '123456'})['data']['token']

print('--- 重复标记 21（应 409）')
r2 = call('PUT', '/drop-points/6/items/21/lost-recovered', adm)
print('  ->', r2.get('http'), (r2.get('body') or {}).get('message'))

print('--- 工单 5 处置积分 → 结案通过')
r3 = call('PUT', '/disputes/5/credit-apply', adm,
          {'action': 'EXECUTE', 'note': '按站点结论执行：本单无需回滚积分，确认后工单结案·通过。'})
print('  ->', r3.get('code'), r3.get('message'))
d5 = call('GET', '/disputes/5', adm)['data']
print('  工单 5 status =', d5['status'], '(1=已结案·通过)')
lost = call('GET', '/drop-points/lost/list?state=pending', adm)['data']
print('  pending =', [(x['id'], x['itemStatus']) for x in lost])
