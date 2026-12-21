# -*- coding: utf-8 -*-
import json
import urllib.request

API = 'http://localhost/api'


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


d = login('user7')
req = urllib.request.Request(API + '/notices/10')
req.add_header('Authorization', 'Bearer ' + d['token'])
with urllib.request.urlopen(req) as r:
    body = json.loads(r.read().decode('utf-8'))['data']
print(json.dumps({k: body.get(k) for k in ('id', 'title', 'status', 'takedownReason', 'appealStatus', 'appealReason', 'matchedItemId', 'images')},
                 ensure_ascii=False, indent=1))
