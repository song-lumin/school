# -*- coding: utf-8 -*-
"""验证：申诉工单状态下拉 change 即刷新（不点查询）"""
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
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes'})
time.sleep(5)

TOTAL = "(() => { const p = document.querySelector('.el-pagination__total'); return p ? p.innerText : 'no-total' })()"
print('before total =', ev(TOTAL), flush=True)

# 打开状态下拉
ev("(() => { const s = document.querySelector('.el-select'); s.querySelector('.el-input__wrapper, .el-select__wrapper').click(); return true })()")
time.sleep(0.6)
# 选「已结案 · 通过」（不点查询）
ev("""(() => { const items = [...document.querySelectorAll('.el-select-dropdown__item')];
  const t = items.find(x => x.innerText.replace(/\\s+/g,'').includes('已结案·通过'));
  if (!t) return 'not-found: ' + items.map(x=>x.innerText).join(' / ');
  t.click(); return 'clicked'; })()""")
time.sleep(2.5)
print('after total =', ev(TOTAL), flush=True)
print('rows =', ev("(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent).slice(0,3).map(r=>r.innerText.split(String.fromCharCode(10))[0]).join(' , '))()"), flush=True)
shot('demo_filter_instant.png')
time.sleep(1)
shot('demo_filter_instant2.png')
