# -*- coding: utf-8 -*-
"""复核导航位置并截取导航条（admin / user1）"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=30)
i = [0]


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e):
    return send('Runtime.evaluate', {'expression': e, 'returnByValue': True}).get('result', {}).get('value')


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})

for u in ['admin', 'user1']:
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.6)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': 'http://localhost/home'})
    time.sleep(3.2)
    print(u, '->', ev("""(() => [...document.querySelectorAll('.header-menu .el-menu-item')].map(e => {
        const r = e.getBoundingClientRect();
        return e.textContent.trim().replace(/\\s+/g,'') + '@' + Math.round(r.left);
      }).join('  '))()"""), flush=True)

    shot = send('Page.captureScreenshot', {'format': 'png', 'clip': {'x': 0, 'y': 0, 'width': 1440, 'height': 62, 'scale': 2}})
    path = OUT + '\\nav_' + u + '.png'
    with open(path, 'wb') as f:
        f.write(base64.b64decode(shot['data']))
    print('  saved', path, flush=True)
