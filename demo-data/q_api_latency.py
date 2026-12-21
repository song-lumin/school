# -*- coding: utf-8 -*-
"""量一下常用接口耗时，找出慢在哪"""
import json
import time
import urllib.request

API = 'http://localhost/api'


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


d = login('admin')
TOKEN = d['token']

PATHS = [
    '/auth/me',
    '/found-items?page=1&size=20',
    '/lost-notices?status=0&page=1&size=6',
    '/disputes?page=1&size=10',
    '/messages/unread-count',
    '/admin/dashboard',
    '/drop-points',
    '/credit/leaderboard',
    '/admin/reports?page=1&size=10',
]

for p in PATHS:
    url = API + p
    req = urllib.request.Request(url)
    req.add_header('Authorization', 'Bearer ' + TOKEN)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req) as r:
            r.read()
        ms = int((time.time() - t0) * 1000)
        print('%-46s %5d ms' % (p, ms))
    except Exception as e:
        print('%-46s ERR %s' % (p, e))
    time.sleep(0.2)
