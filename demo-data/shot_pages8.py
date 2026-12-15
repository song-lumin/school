# -*- coding: utf-8 -*-
"""重截诚信证书页（中文标签版）"""
import base64
import json
import os
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

req = urllib.request.Request(API + '/auth/login',
                             data=json.dumps({'username': 'user1', 'password': '123456'}).encode('utf-8'),
                             method='POST')
req.add_header('Content-Type', 'application/json;charset=UTF-8')
with urllib.request.urlopen(req) as r:
    d = json.loads(r.read().decode('utf-8'))['data']

req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
_id = [0]


def send(method, params=None):
    _id[0] += 1
    ws.send(json.dumps({'id': _id[0], 'method': method, 'params': params or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == _id[0]:
            return msg.get('result', {})


def ev(expr):
    r = send('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
    return r.get('result', {}).get('value')


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 1.5, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/certificates'})
time.sleep(4)
r = send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
open(os.path.join(OUT, '33-certificates.png'), 'wb').write(base64.b64decode(r['data']))
print('SHOT 33-certificates (v2)', flush=True)
print(ev("document.body.innerText.slice(0, 200)")[:200], flush=True)
