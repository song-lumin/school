# -*- coding: utf-8 -*-
"""用无头 Chrome 截取纠纷流程相关页面"""
import json
import os
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'
os.makedirs(OUT, exist_ok=True)


def login(u):
    req = urllib.request.Request(API + '/auth/login',
                                 data=json.dumps({'username': u, 'password': '123456'}).encode('utf-8'),
                                 method='POST')
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['data']


def new_tab():
    req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl']


class Tab:
    def __init__(self):
        self.ws = create_connection(new_tab(), timeout=20)
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({'id': self.id, 'method': method, 'params': params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.id:
                return msg.get('result', {})

    def nav(self, url, wait=2.5):
        self.send('Page.navigate', {'url': url})
        time.sleep(wait)

    def ev(self, expr):
        r = self.send('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def shot(self, name):
        r = self.send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        path = os.path.join(OUT, name + '.png')
        with open(path, 'wb') as f:
            f.write(__import__('base64').b64decode(r['data']))
        print('SHOT', path)


def setup(tab, account, url, dsf=1.5):
    d = login(account)
    tab.send('Emulation.setDeviceMetricsOverride',
             {'width': 1440, 'height': 980, 'deviceScaleFactor': dsf, 'mobile': False})
    tab.nav('http://localhost/login', 2)
    tab.ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    tab.nav(url, 3.5)


t = Tab()
print('CDP connected')

# 1) 认领人视角：我的认领（申诉入口）
setup(t, 'user1', 'http://localhost/claims')
t.shot('01-user-claims')

# 2) 认领人视角：示例物品详情
setup(t, 'user1', 'http://localhost/items/101')
t.shot('02-user-item-detail')

# 3) 站点管理员：纠纷工单
setup(t, 'pointadmin1', 'http://localhost/point-admin')
t.shot('03-point-admin-overview')

# 4) 系统管理员：纠纷管理
setup(t, 'admin', 'http://localhost/admin')
t.shot('04-sys-admin-disputes')

# 5) 系统管理员：待积分处置（点开工单）
setup(t, 'admin', 'http://localhost/admin')
clicked = t.ev("""(() => {
  const rows = [...document.querySelectorAll('button,a,div')].filter(e => e.textContent && e.textContent.trim().length <= 12);
  const b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('处置') || x.textContent.includes('积分'));
  if (b) { b.click(); return b.textContent.trim(); }
  return 'none';
})()""")
print('clicked:', clicked)
time.sleep(2)
t.shot('05-sys-admin-credit-panel')

print('done')
