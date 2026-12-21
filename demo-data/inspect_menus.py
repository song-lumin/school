# -*- coding: utf-8 -*-
"""核对三类账号导航栏可见项"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
i = [0]


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True})
    return r.get('result', {}).get('value')


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})

menu_expr = """(() => {
  const items = [...document.querySelectorAll('.el-menu-item, .el-menu--horizontal > li, nav a, .nav a')];
  return items.map(e => e.textContent.trim().replace(/\\s+/g,'')).filter(Boolean).join(' | ');
})()"""

for u in ['user1', 'pointadmin1', 'admin']:
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.8)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': 'http://localhost/home'})
    time.sleep(3)
    menus = ev(menu_expr)
    print(u, '| role=', d['user'].get('role'), '| menus:', menus, flush=True)

# 顺带验证：管理员能否直接打开 /claims 与 /feedback
for path in ['/claims', '/feedback']:
    send('Page.navigate', {'url': 'http://localhost' + path})
    time.sleep(2.5)
    print('admin ->', path, '| pathname:', ev('location.pathname'),
          '| title:', (ev("document.querySelector('h1,h2,h3') ? document.querySelector('h1,h2,h3').textContent.trim() : ''") or '')[:30], flush=True)
