# -*- coding: utf-8 -*-
"""验证 staff 账号：导航无认领/反馈，头像下拉也无这两项"""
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
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=25)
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

for u in ['user1', 'pointadmin1', 'admin']:
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.8)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': 'http://localhost/home'})
    time.sleep(3)
    nav = ev("""(() => [...document.querySelectorAll('.el-menu-item')].map(e => e.textContent.trim().replace(/\\s+/g,'')).join(' | '))()""")
    # 打开头像下拉，看菜单项
    ev("""(() => { const el = document.querySelector('.user-info'); if (el) el.click(); return 1; })()""")
    time.sleep(1.2)
    drop = ev("""(() => [...document.querySelectorAll('.el-dropdown-menu__item')].map(e => e.textContent.trim()).join(' | '))()""")
    print(u, '| nav:', nav, flush=True)
    print('    dropdown:', drop, flush=True)
