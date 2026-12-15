# -*- coding: utf-8 -*-
"""查 status=3 处理中的纠纷"""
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


d = login('admin')
req = urllib.request.Request(API + '/disputes?page=1&size=50&status=3', method='GET')
req.add_header('Authorization', 'Bearer ' + d['token'])
with urllib.request.urlopen(req) as r:
    res = json.loads(r.read().decode('utf-8'))
rows = (res.get('data') or {}).get('records') or (res.get('data') or {}).get('list') or []
print('total=', (res.get('data') or {}).get('total'))
for x in rows:
    print(x.get('id'), x.get('disputeType'), x.get('applicantName'), x.get('itemTitle'),
          'status=', x.get('status'), 'dispose=', x.get('siteDispose'),
          'checkedAt=', x.get('pointCheckedAt'), 'checkerId=', x.get('pointCheckerId'),
          'sla=', x.get('pointSlaOverdue'), 'remind=', x.get('pointRemindCount'))
