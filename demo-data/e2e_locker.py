# -*- coding: utf-8 -*-
"""端到端：贵重物品审核通过 → 生成取件码 → 失主看到柜号+取件码 → 通知正文含取件码"""
import urllib.request, json, sys

API = 'http://localhost/api'


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {'httpError': e.code, 'body': e.read().decode()[:400]}


def login(username):
    r = call('POST', '/auth/login', body={'username': username, 'password': '123456'})
    return r['data']['token'], r['data']['user']


claimer_tok, claimer = login('user9')     # 13 林可
founder_tok, founder = login('user3')     # 6  王浩（item207 发布人）
admin_tok, admin = login('admin')
print('claimer', claimer['id'], 'founder', founder['id'])

# 1) 认领申请
r = call('POST', '/claims', claimer_tok, {'itemId': 207, 'answer': '卡面是我名字，尾号4471，卡套是透明的'})
print('apply ->', r.get('code'), r.get('message'))
apply_id = r['data']['id']
print('applyId', apply_id, 'status', r['data']['applyStatus'])

# 2) 发布人审核通过
r = call('PUT', f'/claims/{apply_id}/approve', founder_tok)
print('approve ->', r.get('code'), r.get('message'))

# 3) 失主视角：我的认领
r = call('GET', '/claims/my?page=1&size=10', claimer_tok)
row = next((x for x in r['data']['records'] if x['id'] == apply_id), None)
print('my claim:', {k: row.get(k) for k in ('id', 'itemTitle', 'applyStatus', 'dropPointName', 'isValuable', 'lockerNo', 'pickupCode')})

# 4) 通知正文
r = call('GET', '/messages?page=1&size=10', claimer_tok)
for m in r['data']['records'][:6]:
    print('MSG:', m.get('title'), '|', (m.get('content') or '')[:200])
