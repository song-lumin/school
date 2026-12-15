# -*- coding: utf-8 -*-
"""新口径实测：找回只改状态 + 丢失工单走积分处置结案"""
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


def login(u):
    return call('POST', '/auth/login', body={'username': u, 'password': '123456'})['data']['token']


adm = login('admin')
print('--- 列表')
for r in call('GET', '/drop-points/lost/list?state=all', adm)['data']:
    print('  #%s %s | status=%s | lostAt=%s | recoveredAt=%s'
          % (r['id'], r['title'], r['itemStatus'], r['lostAt'], r['lostRecoveredAt']))

print('--- 对 21 标记找回（应只改状态）')
r = call('PUT', '/drop-points/6/items/21/lost-recovered', adm)
print('  ->', r.get('code'), r.get('message'))
after = [x for x in call('GET', '/drop-points/lost/list?state=recovered', adm)['data'] if x['id'] == 21]
print('  recovered 里含 21 =', bool(after), ' itemStatus =', after[0]['itemStatus'] if after else None)
item = call('GET', '/items/21', adm)['data']
print('  物品 21 状态 =', item.get('itemStatus'), '（仍是 8 丢失待查，不重新公开）')

print('--- 重复标记（应 409）')
r2 = call('PUT', '/drop-points/6/items/21/lost-recovered', adm)
print('  ->', r2.get('http'), (r2.get('body') or {}).get('message'))

print('--- 工单 5 处置积分 → 结案通过')
r3 = call('PUT', '/disputes/5/credit-apply', adm,
          {'action': 'EXECUTE', 'note': '按站点结论执行：本单无需回滚积分，确认后工单结案·通过。'})
print('  ->', r3.get('code'), r3.get('message'))
d5 = call('GET', '/disputes/5', adm)['data']
print('  工单 5 status =', d5['status'], '（1=已结案·通过）')
print('  物品 20 仍在未找回 =',
      any(x['id'] == 20 for x in call('GET', '/drop-points/lost/list?state=pending', adm)['data']))
