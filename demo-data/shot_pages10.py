# -*- coding: utf-8 -*-
"""补截：反馈中心 - 我的纠纷申诉 tab"""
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


d = login('user1')
req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
i = [0]


def send(method, params=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': method, 'params': params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == i[0]:
            return m.get('result', {})


def ev(e):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True})
    return r.get('result', {}).get('value')


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 1.5, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/feedback'})
time.sleep(4)

res = ev("""(() => {
  const tabs = [...document.querySelectorAll('.el-tabs__item')];
  const t = tabs.find(e => e.textContent.includes('纠纷'));
  if (t) { t.click(); return 'clicked:' + t.textContent.trim(); }
  return 'notfound:' + tabs.map(e=>e.textContent.trim()).join('|');
})()""")
print(res, flush=True)
time.sleep(2.5)

r = send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
open(os.path.join(OUT, '36-feedback.png'), 'wb').write(base64.b64decode(r['data']))
print('SHOT 36-feedback (dispute tab)', flush=True)
print((ev('document.body.innerText') or '')[40:420], flush=True)
