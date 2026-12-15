# -*- coding: utf-8 -*-
"""只截申诉工单列表（关掉自动弹出的处置弹窗）"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

JS_CLOSE = "(() => { const m = document.querySelector('.el-overlay-dialog .el-dialog__headerbtn'); if (m) { m.click(); return 'closed'; } return 'none'; })()"
JS_ROWS = "(() => [...document.querySelectorAll('.el-table__row')].filter(r => r.offsetParent).map(r => r.innerText.split(String.fromCharCode(10)).join(' | ')).join(' ;; '))()"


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
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes&dispute=5'})
time.sleep(6)
print('close=', ev(JS_CLOSE), flush=True)
time.sleep(1.2)
print('rows=', ev(JS_ROWS), flush=True)
shot('demo_lost_disputes.png')
