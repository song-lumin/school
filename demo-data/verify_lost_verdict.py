# -*- coding: utf-8 -*-
"""检查丢失清单是否带 siteVerdict / disputeStatus"""
import json, urllib.request

API = 'http://localhost/api'


def login(u):
    r = urllib.request.Request(API + '/auth/login',
                               data=json.dumps({'username': u, 'password': '123456'}).encode(), method='POST')
    r.add_header('Content-Type', 'application/json;charset=UTF-8')
    return json.loads(urllib.request.urlopen(r).read().decode())['data']


def get(path, token):
    r = urllib.request.Request('http://localhost/api' + path)
    r.add_header('Authorization', 'Bearer ' + token)
    return json.loads(urllib.request.urlopen(r).read().decode())


d = login('admin')
res = get('/drop-points/lost/list?state=all', d['token'])
print('code', res.get('code'))
for r in res.get('data') or []:
    print(r['id'], r['title'][:12], 'status', r['itemStatus'], 'dispute', r.get('disputeId'),
          r.get('disputeStatus'), 'verdict', r.get('siteVerdict'), 'recovered', bool(r.get('lostRecoveredAt')))
