# -*- coding: utf-8 -*-
"""首页截图"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

JS_ROWS = "(() => [...document.querySelectorAll('.notice-row')].map(r => r.innerText.split(String.fromCharCode(10)).join(' | ')).join(' ;; '))()"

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


def shot(name, clip=None):
    p = {'format': 'png'}
    if clip:
        p['clip'] = clip
    r = send('Page.captureScreenshot', p)
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/'})
time.sleep(6)
print('rows=', ev(JS_ROWS), flush=True)
shot('demo_home_notices.png')
# 滚到寻物启事区块再截视口
ev("(() => { const s = document.querySelector('.notice-section'); if (s) { s.scrollIntoView({block:'center'}); return 'ok'; } return 'none'; })()")
time.sleep(1.2)
shot('demo_home_notices.png')
