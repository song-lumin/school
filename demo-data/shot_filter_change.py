# -*- coding: utf-8 -*-
"""截图：状态筛选选完立即刷新（不点查询），选「已结案·驳回」Total 3"""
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


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 760, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes'})
time.sleep(5)

OPEN = "(() => { const s = [...document.querySelectorAll('.el-select')].filter(x=>x.offsetParent)[0]; s.querySelector('.el-input__wrapper, .el-select__wrapper').click(); return 'opened' })()"
PICK = """(() => { const items = [...document.querySelectorAll('.el-select-dropdown__item')].filter(x=>x.offsetParent);
  const t = items.find(x => x.innerText.replace(/\\s+/g,'').includes('%s'));
  if (!t) return 'not-found'; t.click(); return 'picked'; })()"""
TOTAL = "(() => [...document.querySelectorAll('.el-pagination__total')].filter(x=>x.offsetParent).map(x=>x.innerText).join('|'))()"


def close_dd():
    ev("document.body.dispatchEvent(new MouseEvent('mousedown', {bubbles:true})); document.body.dispatchEvent(new MouseEvent('mouseup', {bubbles:true}))")


print(ev(OPEN), flush=True)
time.sleep(0.5)
print(ev(PICK % '已结案·通过'), flush=True)
time.sleep(2.2)
print('total 通过 =', ev(TOTAL), flush=True)

# 再切到驳回，验证无需查询
print(ev(OPEN), flush=True)
time.sleep(0.5)
print(ev(PICK % '已结案·驳回'), flush=True)
time.sleep(2.2)
print('total 驳回 =', ev(TOTAL), flush=True)
close_dd()
time.sleep(0.6)
shot('demo_filter_change.png')
