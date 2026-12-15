# -*- coding: utf-8 -*-
"""截图：申诉工单筛「处理中」"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

JS_OPEN = "(() => { const s = [...document.querySelectorAll('.el-select')].filter(x => x.offsetParent)[0]; if (!s) return 'no-sel'; const w = s.querySelector('.el-select__wrapper') || s.querySelector('.el-input__inner'); if (!w) return 'no-wrap'; w.click(); return 'ok'; })()"
JS_PICK = "(() => { const items = [...document.querySelectorAll('.el-select-dropdown__item')].filter(i => i.offsetParent); const t = items.find(i => i.textContent.indexOf('\u5904\u7406\u4e2d') >= 0); if (!t) return 'no-item:' + items.map(i => i.textContent.trim()).join('/'); t.click(); return 'ok'; })()"
JS_QUERY = "(() => { const b = [...document.querySelectorAll('button')].filter(x => x.offsetParent).find(x => x.textContent.trim() === '\u67e5\u8be2'); if (!b) return 'no-btn'; b.click(); return 'ok'; })()"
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

send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes'})
time.sleep(5.5)
print('open=', ev(JS_OPEN), flush=True)
time.sleep(0.8)
print('pick=', ev(JS_PICK), flush=True)
time.sleep(0.8)
print('query=', ev(JS_QUERY), flush=True)
time.sleep(2.5)
print('rows=', ev(JS_ROWS), flush=True)
shot('demo_dispute_processing.png')
