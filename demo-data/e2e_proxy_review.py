# -*- coding: utf-8 -*-
"""代审全流程验证：管理员代审 → 先提醒发布人/站点 → 取件后不发认领 +1，拾获 +3 照发"""
import urllib.request, json


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request('http://localhost/api' + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def login(u):
    s, r = call('POST', '/auth/login', body={'username': u, 'password': '123456'})
    return r['data']['token'], r['data']['user']


admin, _ = login('admin')
pub, pubu = login('user7')      # 11 郑一鸣（item8 发布人）
cli, cliu = login('user3')      # 6  王浩（apply14 申请人）
pa, _ = login('pointadmin1')    # 2  周敏（点位 1）

print('== 代审前 ==')
s, r = call('GET', '/claims/my?page=1&size=20', cli)
print('claimer credit before:', s)

print('== 管理员代审 apply 14 ==')
print(call('PUT', '/claims/14/approve', admin))

s, r = call('GET', '/claims/my?page=1&size=20', cli)
row = next((x for x in r['data']['records'] if x['id'] == 14), None)
print('apply14:', {k: row.get(k) for k in ('applyStatus', 'reviewedByAdmin', 'dropPointName')} if row else None)

for name, tok in (('发布人', pub), ('点位负责人', pa)):
    s, r = call('GET', '/messages?page=1&size=5', tok)
    print(name, '最新消息:', [(m.get('title'), (m.get('content') or '')[:80]) for m in r['data']['records'][:2]])

print('== 认领人取件 ==')
print(call('PUT', '/claims/14/pickup', cli,
           {'pickupPhoto': '/uploads/test_pickup.jpg', 'pickupSignature': '/uploads/test_sign.png'}))
