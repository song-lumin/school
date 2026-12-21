# -*- coding: utf-8 -*-
"""验证：列表只在进行中；被下架可修改重提"""
import json
import urllib.request

API = 'http://localhost/api'


def login(u, pw='123456'):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': pw}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


def get(path, token):
    req = urllib.request.Request(API + path)
    req.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))


def put(path, token, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode('utf-8'), method='PUT')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    req.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))


# 1 公开列表：7 条且全部 status=0
pub = get('/lost-notices?status=0&page=1&size=20', '')
print('public total =', pub['data']['total'],
      'statuses =', sorted({r['status'] for r in pub['data']['records']}))

# 2 未登录不传 status 时后端仍会返回全部——前端已固定 status=0，这里只看前端行为
# 3 被下架列表（发布者视角）
d = login('user2')  # id 5 李思雨，管启事 #4 与 #10 #11? 先看
mine = get('/my-takedowns', d['token'])
print('takedowns notices =', [(n['id'], n['title'][:8], n['takedownReason'][:12]) for n in mine['data']['notices']])

# 4 用有下架启事的账号做修改重提：先确认 #4 的 owner
owner = None
for uid, name in [(4, 'user1'), (5, 'user2'), (6, 'user3'), (7, 'user4'), (9, 'user5'), (10, 'user6'),
                  (11, 'user7'), (12, 'user8'), (13, 'user9'), (14, 'user10'), (16, 'user11')]:
    pass
