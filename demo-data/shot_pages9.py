# -*- coding: utf-8 -*-
"""重截：归档页（需站点权限，用 admin）+ 证书页（计次标签已修正）"""
import base64
import json
import os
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


class Tab:
    def __init__(self):
        req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
        with urllib.request.urlopen(req) as r:
            self.ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
        self.i = 0
        self.send('Emulation.setDeviceMetricsOverride',
                  {'width': 1440, 'height': 980, 'deviceScaleFactor': 1.5, 'mobile': False})

    def send(self, method, params=None):
        self.i += 1
        self.ws.send(json.dumps({'id': self.i, 'method': method, 'params': params or {}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get('id') == self.i:
                return m.get('result', {})

    def ev(self, e):
        r = self.send('Runtime.evaluate', {'expression': e, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def go(self, account, url, wait=4):
        d = login(account)
        self.send('Page.navigate', {'url': 'http://localhost/login'})
        time.sleep(2)
        self.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
            json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def shot(self, name):
        r = self.send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        open(os.path.join(OUT, name + '.png'), 'wb').write(base64.b64decode(r['data']))
        print('SHOT', name, '|', (self.ev('document.title') or '')[:20], '|', (self.ev('location.pathname') or ''), flush=True)


t = Tab()
t.go('admin', 'http://localhost/archive')
t.shot('32-archive')
t.go('user1', 'http://localhost/certificates')
t.shot('33-certificates')
print('done9', flush=True)
