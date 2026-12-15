# -*- coding: utf-8 -*-
"""演示数据页面巡检截图"""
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
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=40)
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


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})


def shot(name):
    r = send('Page.captureScreenshot', {'format': 'png'})
    p = OUT + '\\' + name + '.png'
    with open(p, 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('saved', p, flush=True)


def as_user(u, url, name, wait=3.5):
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.6)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': url})
    time.sleep(wait)
    shot(name)


as_user('user1', 'http://localhost/items', 'demo_items')
as_user('user1', 'http://localhost/messages', 'demo_messages')
as_user('user1', 'http://localhost/certificates', 'demo_cert')
as_user('pointadmin1', 'http://localhost/point-admin', 'demo_point')
as_user('admin', 'http://localhost/admin', 'demo_admin')
