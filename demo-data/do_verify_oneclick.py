# -*- coding: utf-8 -*-
"""真跑一次丢失工单积分处置（EXECUTE），验证接口与结案效果"""
import json, urllib.request

API = 'http://localhost/api'


def login(u):
    r = urllib.request.Request(API + '/auth/login',
                               data=json.dumps({'username': u, 'password': '123456'}).encode(), method='POST')
    r.add_header('Content-Type', 'application/json;charset=UTF-8')
    return json.loads(urllib.request.urlopen(r).read().decode())['data']


d = login('admin')
print('before :', d['user']['realName'])
body = json.dumps({'action': 'EXECUTE', 'note': '实物被他人取走，无责任人，不扣任何积分，物品按丢失留在丢失管理'},
                  ensure_ascii=False).encode()
r = urllib.request.Request(API + '/disputes/5/credit-apply', data=body, method='PUT')
r.add_header('Content-Type', 'application/json;charset=UTF-8')
r.add_header('Authorization', 'Bearer ' + d['token'])
try:
    print('apply  :', urllib.request.urlopen(r).read().decode()[:300])
except urllib.error.HTTPError as e:
    print('apply err:', e.code, e.read().decode()[:300])

res = json.loads(urllib.request.urlopen(
    urllib.request.Request(API + '/disputes?page=1&size=50',
                           headers={'Authorization': 'Bearer ' + d['token']})).read().decode())
for row in res['data']['records']:
    if row['id'] == 5:
        print('after  : id=5 status=', row['status'], 'creditItems=', row.get('creditActualItems'),
              'handledAt=', row.get('creditHandledAt'))
