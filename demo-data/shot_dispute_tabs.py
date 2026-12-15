# -*- coding: utf-8 -*-
"""截图：管理员申诉工单、点位纠纷核验、用户纠纷列表"""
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


def shot(name):
    r = send('Page.captureScreenshot', {'format': 'png'})
    with open(OUT + '\\' + name + '.png', 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


def click_text(t):
    return ev("""(() => {
      const els = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && e.textContent.trim() === %s);
      if (!els.length) return 'miss';
      els[0].click();
      return 'ok';
    })()""" % json.dumps(t))


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})


def as_user(u, url):
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.6)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': url})
    time.sleep(3.2)


as_user('admin', 'http://localhost/admin')
print('tab:', click_text('申诉工单'), flush=True)
time.sleep(2.5)
shot('demo_admin_dispute')

as_user('pointadmin1', 'http://localhost/point-admin')
print('tab:', click_text('纠纷核验 (2)'), flush=True)
if True:
    click_text('纠纷核验')
time.sleep(2.5)
shot('demo_point_dispute')

as_user('user1', 'http://localhost/items')
shot('demo_items2')
