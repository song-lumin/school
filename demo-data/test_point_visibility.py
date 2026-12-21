# -*- coding: utf-8 -*-
"""验证投放点权限：未登录/普通用户看不到，管理员/点位负责人/认领通过者看得到"""
import json
import urllib.request

API = 'http://localhost/api'


def call(path, token=None):
    req = urllib.request.Request(API + path)
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode(),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))['data']


def brief(items):
    out = []
    for it in items[:6]:
        out.append({'id': it['id'], 'point': it.get('dropPointName'), 'locked': it.get('pointLocked'),
                    'phone': it.get('dropPointAdminPhone')})
    return out


print('--- 未登录 ---')
r = call('/found-items?page=1&size=6')
print('total', r['data'].get('total'))
print(brief(r['data']['records']))
if r['data']['records']:
    one = r['data']['records'][0]
    print('detail', call('/found-items/%d' % one['id'])['data'].get('dropPointName'),
          call('/found-items/%d' % one['id'])['data'].get('pointLocked'))

for u in ('user1', 'user9', 'admin', 'pointadmin1'):
    t = login(u)['token']
    r = call('/found-items?page=1&size=6', t)
    vis = [x for x in r['data']['records'] if x.get('dropPointName')]
    print('--- %s：可见 %d/%d ---' % (u, len(vis), len(r['data']['records'])))
    print(brief(r['data']['records']))
