# -*- coding: utf-8 -*-
"""再跑一次提醒，确认多站点负责人只收一条；随后清掉测试消息"""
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


tk = login('admin')['token']
print('CLAIM ->', req('/admin/remind-pending?type=CLAIM', 'POST', token=tk)['message'])
print('DISPUTE ->', req('/admin/remind-pending?type=DISPUTE', 'POST', token=tk)['message'])
m = req('/messages?page=1&size=4', token=login('pointadmin1')['token'])['data']
for x in m['records'][:2]:
    print('周敏收到:', x['title'], '|', x['content'])
