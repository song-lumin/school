# -*- coding: utf-8 -*-
"""管理员/站点账号导航改版后，重截管理端与站点端页面截图"""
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
            self.ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=25)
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

    def go(self, account, url, wait=3.5):
        d = login(account)
        self.send('Page.navigate', {'url': 'http://localhost/login'})
        time.sleep(1.8)
        self.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
            json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def tab(self, text, wait=2.2):
        r = self.ev("""(() => {
          const items = [...document.querySelectorAll('.el-tabs__item, .admin-tab, .tab-item')];
          const hit = items.find(e => e.textContent.trim().includes(%s));
          if (hit) { hit.click(); return 'ok:' + hit.textContent.trim(); }
          return 'nf:' + items.map(e => e.textContent.trim()).join('|');
        })()""" % json.dumps(text))
        time.sleep(wait)
        return r

    def shot(self, name):
        r = self.send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        open(os.path.join(OUT, name + '.png'), 'wb').write(base64.b64decode(r['data']))
        print('SHOT', name, flush=True)


A = 'admin'
t = Tab()

# 管理端
t.go(A, 'http://localhost/admin')
t.shot('04-sys-admin-disputes')
print('tab 申诉工单:', t.tab('申诉工单'), flush=True)
t.shot('06-admin-dispute-list')
print('tab 用户管理:', t.tab('用户管理'), flush=True)
t.shot('25-admin-users')
print('tab 积分管理:', t.tab('积分'), flush=True)
t.shot('26-admin-credits')
print('tab 站点管理:', t.tab('站点'), flush=True)
t.shot('27-admin-points')
print('tab 风控预警:', t.tab('风控'), flush=True)
t.shot('28-admin-risk')
print('tab 举报审查:', t.tab('举报'), flush=True)
t.shot('34-admin-reports')
print('tab 监控调取:', t.tab('监控'), flush=True)
t.shot('35-admin-camera')
t.go(A, 'http://localhost/archive')
t.shot('32-archive')

# 站点端
t.go('pointadmin1', 'http://localhost/point-admin')
t.shot('03-point-admin-overview')
print('tab 纠纷核验:', t.tab('纠纷'), flush=True)
t.shot('12-point-dispute-tab')
print('done13', flush=True)
