# -*- coding: utf-8 -*-
"""复核认领管理行高 + 失物招领卡片"""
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


def shot(n):
    r = send('Page.captureScreenshot', {'format': 'png'})
    with open(OUT + '\\' + n + '.png', 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('saved', n, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})
d = login('user1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.6)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/claims'})
time.sleep(3.2)
print(ev("""(() => {
  const rows = [...document.querySelectorAll('.el-table__body tr')];
  return rows.map(r => Math.round(r.getBoundingClientRect().height)).join(',');
})()"""), flush=True)
shot('demo_claims2')
send('Page.navigate', {'url': 'http://localhost/items'})
time.sleep(3)
shot('demo_items3')
