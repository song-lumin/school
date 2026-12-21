# -*- coding: utf-8 -*-
"""验证：发布者能看到自己的下架启事，并能修改后重新公开"""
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
    r.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read().decode('utf-8'))


d = login('user7')  # id 11 郑一鸣：名下 #4、#10 被下架
mine = req('/my-takedowns', d['token'])
print('notices:', [(n['id'], n['title'], n['status'], n['takedownReason'][:16]) for n in mine['data']['notices']])

# 修改 #4 并重新提交
detail = req('/lost-notices/4', d['token'])['data']
body = {
    'title': detail['title'],
    'category': detail['category'],
    'description': (detail.get('description') or '') + '（已补充杯身细节：把手内侧有一道细裂纹）',
    'lostLocation': detail['lostLocation'],
    'lostTime': (detail['lostTime'] or '')[:19],
    'contactInfo': detail['contactInfo']
}
out = req('/lost-notices/4', d['token'], 'PUT', body)
print('update result:', out.get('message'), '| status =', out['data']['status'],
      '| appeal =', out['data'].get('appealStatus'))
