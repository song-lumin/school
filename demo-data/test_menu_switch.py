# -*- coding: utf-8 -*-
"""验证：点顶部菜单能切换（/home -> 管理工作台），并留一张干净的筛选截图"""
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

send('Page.navigate', {'url': 'http://localhost/home'})
time.sleep(4)
print('at home:', ev('location.pathname'), flush=True)

# 点菜单「管理工作台」
print('menu click:', ev("""(() => { const it = [...document.querySelectorAll('.el-menu-item')].find(x=>x.innerText.includes('管理工作台')); if(!it) return 'no-menu'; it.click(); return 'clicked' })()"""), flush=True)
time.sleep(0.35)
print('loading bar active:', ev("document.querySelector('.route-progress')?.className"), flush=True)
time.sleep(3)
print('now at:', ev('location.pathname + location.search'), flush=True)

send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes'})
time.sleep(5)
# 先选中「已结案 · 驳回」看是否即时刷新
ev("(() => { const s = [...document.querySelectorAll('.el-select')].filter(x=>x.offsetParent)[1]; s.querySelector('.el-input__wrapper, .el-select__wrapper').click(); return true })()")
time.sleep(0.6)
print('select opt:', ev("""(() => { const items = [...document.querySelectorAll('.el-select-dropdown__item')].filter(x=>x.offsetParent);
  const t = items.find(x => x.innerText.replace(/\\s+/g,'').includes('已结案·驳回'));
  if (!t) return 'not-found: ' + items.map(x=>x.innerText).join(' / ');
  t.click(); return 'clicked'; })()"""), flush=True)
time.sleep(2.5)
print('total:', ev("(() => [...document.querySelectorAll('.el-pagination__total')].filter(x=>x.offsetParent).map(x=>x.innerText).join('|'))()"), flush=True)
time.sleep(0.5)
shot('demo_filter_instant2.png')
