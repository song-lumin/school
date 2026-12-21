# -*- coding: utf-8 -*-
import json
import urllib.error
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
for path in ('/lost-notices/10', '/lost-notices?page=1&size=50'):
    req = urllib.request.Request(API + path)
    req.add_header('Authorization', 'Bearer ' + d['token'])
    try:
        with urllib.request.urlopen(req) as r:
            body = json.loads(r.read().decode('utf-8'))
            data = body.get('data')
            if isinstance(data, dict) and 'records' in data:
                print(path, '-> total', data.get('total'), 'statuses', [x.get('status') for x in data['records']],
                      'appeal', [x.get('appealStatus') for x in data['records']])
            elif isinstance(data, dict):
                print(path, '->', json.dumps({k: data.get(k) for k in ('id', 'title', 'status', 'takedownReason', 'appealStatus', 'matchedItemId', 'appealReason')}, ensure_ascii=False))
            else:
                print(path, '->', data)
    except urllib.error.HTTPError as e:
        print(path, 'HTTP', e.code, e.read().decode('utf-8')[:160])
