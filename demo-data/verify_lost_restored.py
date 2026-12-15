# -*- coding: utf-8 -*-
"""验证丢失管理数据复原（丢失2/找到1/全部3），截图后自动关闭测试页"""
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
    info = json.loads(r.read().decode('utf-8'))
ws = create_connection(info['webSocketDebuggerUrl'], timeout=40)
MY_ID = info['id']
i = [0]


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 820, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin?tab=lost'})
time.sleep(5)

ev("""(() => { const nav = [...document.querySelectorAll('.el-tabs__nav')].filter(n=>n.offsetParent!==null)[0];
  const it = [...nav.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.trim()==='丢失管理'); if (it) it.click(); return 1 })()""")
time.sleep(2.5)
print('丢失页行数:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
  return t ? [...t.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).length : -1 })()"""), flush=True)
print('筛选数字:', ev("""(() => [...document.querySelectorAll('.el-radio-button, .el-radio__label')].filter(x=>x.offsetParent).map(x=>x.innerText.trim()).join(' | '))()"""), flush=True)

r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\demo_lost_restored.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)

ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY_ID, method='PUT'), timeout=8).read()
    print('测试页已关闭', flush=True)
except Exception:
    pass
