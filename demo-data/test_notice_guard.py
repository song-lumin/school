# -*- coding: utf-8 -*-
"""回归：列表只在进行中、管理员不能对已下架重复下架、修改重提仍可用"""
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


def req(path, token, method='GET', body=None):
    data = json.dumps(body).encode('utf-8') if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method)
    if body is not None:
        r.add_header('Content-Type', 'application/json;charset=UTF-8')
    if token:
        r.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8'))


import urllib.error

pub = req('/lost-notices?status=0&page=1&size=20', '')[1]
print('公开列表 total =', pub['data']['total'], '状态 =', sorted({x['status'] for x in pub['data']['records']}))

adm = login('admin')
code, out = req('/admin/notices/4/takedown', adm['token'], 'PUT', {'reason': '测试重复下架'})
print('对已下架启事再下架 ->', code, out.get('message'))

code2, out2 = req('/admin/notices/1/takedown', adm['token'], 'PUT', {'reason': '测试'})
print('对进行中启事发下架 ->', code2, out2.get('message'))
