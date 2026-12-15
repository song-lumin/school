# -*- coding: utf-8 -*-
"""第六批：补齐缺失页面（寻物启事/归档/证书/登录/举报审查/监控调取）"""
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
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({'id': self.id, 'method': method, 'params': params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.id:
                return msg.get('result', {})

    def nav(self, url, wait=3):
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def ev(self, expr):
        r = self.send('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def shot(self, name):
        r = self.send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        open(os.path.join(OUT, name + '.png'), 'wb').write(base64.b64decode(r['data']))
        print('SHOT', name, flush=True)

    def click(self, text, nth=0):
        return self.ev("""(() => {
          const t = %s, n = %d;
          const all = [...document.querySelectorAll('*')]
            .filter(e => e.textContent && e.textContent.trim() === t && e.childElementCount === 0);
          if (all.length > n) { all[n].click(); return 'exact:' + all.length; }
          return 'nf';
        })()""" % (json.dumps(text), nth))


def setup(t, account, url, dsf=1.5):
    if account:
        d = login(account)
        t.send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': dsf, 'mobile': False})
        t.nav('http://localhost/login', 2)
        t.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
            json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    else:
        t.send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': dsf, 'mobile': False})
        t.nav('http://localhost/login', 2)
        t.ev("localStorage.clear();")
    t.nav(url, 3.5)


t = Tab()

# 19 登录页（未登录）
setup(t, None, 'http://localhost/login')
t.shot('30-login')

# 寻物启事
setup(t, 'user1', 'http://localhost/notices')
t.shot('31-lost-notices')

# 归档
setup(t, 'user1', 'http://localhost/archive')
t.shot('32-archive')

# 诚信证书
setup(t, 'user1', 'http://localhost/certificates')
t.shot('33-certificates')

# 管理端：举报审查 / 监控调取
setup(t, 'admin', 'http://localhost/admin')
for name, shot in [('举报审查', '34-admin-reports'), ('监控调取', '35-admin-camera')]:
    print(name, t.click(name), flush=True)
    time.sleep(2.2)
    t.shot(shot)

print('done6', flush=True)
