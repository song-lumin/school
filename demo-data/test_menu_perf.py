# -*- coding: utf-8 -*-
"""实测：点「管理工作台」到页面出现耗时（冷缓存 / 热缓存）"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'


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


def ev(e, await_promise=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': await_promise})
    return r.get('result', {}).get('value')


CLICK = """new Promise((res) => {
  const t0 = performance.now();
  const item = [...document.querySelectorAll('.el-menu-item')].find(x => x.innerText.includes('管理工作台'));
  if (!item) { res(-2); return }
  item.click();
  const tick = () => {
    const dt = performance.now() - t0;
    if (location.pathname === '/admin' && document.querySelector('.el-tabs')) { res(Math.round(dt)); return }
    if (dt > 8000) { res(-1); return }
    requestAnimationFrame(tick);
  };
  tick();
})"""

send('Network.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

# 冷缓存：清掉再测
send('Network.clearBrowserCache')
send('Page.navigate', {'url': 'http://localhost/home'})
time.sleep(4)
print('cold (清缓存后首次点击) =', ev(CLICK, True), 'ms', flush=True)

# 热缓存：回首页再点一次
send('Page.navigate', {'url': 'http://localhost/home'})
time.sleep(3)
print('warm (有缓存再点击) =', ev(CLICK, True), 'ms', flush=True)
