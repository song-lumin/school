# -*- coding: utf-8 -*-
"""丢失管理：接口 + 一键确认丢失 实跑"""
import json
import urllib.request
import urllib.error

API = 'http://localhost/api'


def call(method, path, token=None, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return {'http': e.code, 'body': json.loads(e.read().decode('utf-8'))}


def login(u):
    return call('POST', '/auth/login', body={'username': u, 'password': '123456'})['data']['token']


adm = login('admin')
pa1 = login('pointadmin1')
pa2 = login('pointadmin2')

print('--- admin / all')
for r in call('GET', '/drop-points/lost/list?state=all', adm)['data']:
    print('  #%s %s | %s | status=%s | lostAt=%s | recoveredAt=%s | dispute=%s'
          % (r['id'], r['title'], r['pointName'], r['itemStatus'], r['lostAt'], r['lostRecoveredAt'], r['disputeId']))

print('--- admin / pending count =',
      len(call('GET', '/drop-points/lost/list?state=pending', adm)['data']))
print('--- admin / recovered count =',
      len(call('GET', '/drop-points/lost/list?state=recovered', adm)['data']))
print('--- pa1(图书馆/宿舍/体育馆) =', len(call('GET', '/drop-points/lost/list?state=all', pa1)['data']))
print('--- pa2(活动中心/教学楼) =', len(call('GET', '/drop-points/lost/list?state=all', pa2)['data']))

print('--- 一键确认丢失（工单 5）')
before = call('GET', '/disputes/5', adm)
print('  before: status=', before['data']['status'], ' item=', before['data']['itemId'])
r = call('PUT', '/disputes/5/credit-apply', adm,
         {'action': 'EXECUTE', 'note': '站点核查确认实物未能找回，本单按丢失结案（无需回滚积分）。'})
print('  apply ->', r.get('code'), r.get('message'))
after = call('GET', '/disputes/5', adm)
print('  after: status=', after['data']['status'], ' handlerNote=', after['data']['handlerNote'])
lost = call('GET', '/drop-points/lost/list?state=pending', adm)['data']
print('  pending 里仍有 item20 =', any(x['id'] == 20 for x in lost))
