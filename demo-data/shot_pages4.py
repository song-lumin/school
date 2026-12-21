# -*- coding: utf-8 -*-
"""第四批：站点现场核验表单 + 系统积分处置（执行）面板"""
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
          const inc = [...document.querySelectorAll('button,a,div,span,li')]
            .filter(e => e.textContent && e.textContent.includes(t))
            .sort((a,b) => a.childElementCount - b.childElementCount);
          if (inc.length > n) { inc[n].click(); return 'inc:' + inc.length; }
          return 'nf';
        })()""" % (json.dumps(text), nth))


def setup(t, account, url, dsf=1.5):
    d = login(account)
    t.send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': dsf, 'mobile': False})
    t.nav('http://localhost/login', 2)
    t.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    t.nav(url, 3.5)


t = Tab()

# 13) 站点 · 现场核验表单
setup(t, 'pointadmin1', 'http://localhost/point-admin')
print('tab', t.click('纠纷核验'), flush=True)
time.sleep(2)
print('open', t.click('现场核验'), flush=True)
time.sleep(2.5)
t.shot('13-point-verify-form')

# 14) 系统管理员 · 积分处置（执行）面板，904 待积分处置
setup(t, 'admin', 'http://localhost/admin')
print('tab2', t.click('申诉工单'), flush=True)
time.sleep(2)
print('credit', t.click('处置积分'), flush=True)
time.sleep(2.5)
t.shot('14-admin-credit-execute')

print('done4', flush=True)
