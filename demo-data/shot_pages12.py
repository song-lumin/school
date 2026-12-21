# -*- coding: utf-8 -*-
"""重截首页与失物招领列表（卡片统一后）"""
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


class Tab:
    def __init__(self):
        req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
        with urllib.request.urlopen(req) as r:
            self.ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
        self.i = 0
        self.send('Emulation.setDeviceMetricsOverride',
                  {'width': 1440, 'height': 980, 'deviceScaleFactor': 1.5, 'mobile': False})

    def send(self, m, p=None):
        self.i += 1
        self.ws.send(json.dumps({'id': self.i, 'method': m, 'params': p or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.i:
                return msg.get('result', {})

    def ev(self, e):
        r = self.send('Runtime.evaluate', {'expression': e, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def go(self, url, wait=4):
        self.send('Page.navigate', {'url': 'http://localhost/login'})
        time.sleep(2)
        self.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
            json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def shot(self, name):
        r = self.send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        open(os.path.join(OUT, name + '.png'), 'wb').write(base64.b64decode(r['data']))
        print('SHOT', name, flush=True)


t = Tab()
t.go('http://localhost/items')
t.shot('21-item-list')
t.go('http://localhost/home')
t.shot('20-home')
print('done12', flush=True)
