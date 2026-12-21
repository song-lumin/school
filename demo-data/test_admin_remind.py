# -*- coding: utf-8 -*-
"""验证：仪表盘待办计数 + 一键提醒真的会投递站内消息"""
import json
import urllib.request

API = 'http://localhost/api'


def req(path, method='GET', token=None, body=None):
    r = urllib.request.Request(API + path, method=method)
    if token:
        r.add_header('Authorization', 'Bearer ' + token)
    if body is not None:
        r.add_header('Content-Type', 'application/json;charset=UTF-8')
        r.data = json.dumps(body).encode()
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read().decode('utf-8'))


def login(u):
    return req('/auth/login', 'POST', body={'username': u, 'password': '123456'})['data']


admin = login('admin')
tk = admin['token']
d = req('/admin/dashboard', token=tk)['data']
print('待审核认领:', d.get('pendingClaims'), ' 待处理工单:', d.get('pendingDisputes'), ' 认领累计:', d.get('totalClaims'))

# 提醒认领
r = req('/admin/remind-pending?type=CLAIM', 'POST', token=tk)
print('提醒认领 ->', r['code'], r['message'], r['data'])

# 提醒工单
r = req('/admin/remind-pending?type=DISPUTE', 'POST', token=tk)
print('提醒工单 ->', r['code'], r['message'], r['data'])

# 查一下发布人/点位负责人是否收到
for u in ('user1', 'user2', 'pointadmin1'):
    t = login(u)['token']
    m = req('/messages?page=1&size=5', token=t)['data']
    print('--- %s 最新消息 ---' % u)
    for x in m['records'][:3]:
        print('   ', x['bizType'], '|', x['title'])
