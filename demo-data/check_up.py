# -*- coding: utf-8 -*-
import urllib.request, json

def post(url, data):
    req = urllib.request.Request(url, data=json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())

def get(url, token=None):
    req = urllib.request.Request(url)
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())

r = post('http://localhost/api/auth/login', {'username': 'admin', 'password': '123456'})
print('login code', r['code'])
tok = r['data']['token']
d = get('http://localhost/api/admin/dashboard', tok)['data']
print('items', d.get('totalItems'), 'published', d.get('publicItems'), 'claimed', d.get('claimedItems'), 'users', d.get('totalUsers'))
print('pendingClaims', d.get('pendingClaims'), 'pendingDisputes', d.get('pendingDisputes'))

