# -*- coding: utf-8 -*-
import urllib.request, json


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request('http://localhost/api' + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode()[:800]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:800]


st, body = call('POST', '/auth/login', body={'username': 'admin', 'password': '123456'})
tok = json.loads(body)['data']['token']
for p in ['/drop-points/lost/list?state=all', '/admin/dashboard', '/items?page=1&size=1&itemStatus=1']:
    s, b = call('GET', p, tok)
    print(p, '->', s, b[:300])
