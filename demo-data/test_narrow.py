# -*- coding: utf-8 -*-
"""窄窗口（宽 445px）验证：菜单是否全部露出、点击能否切页"""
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


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


def shot(name):
    r = send('Page.captureScreenshot', {'format': 'png'})
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 445, 'height': 760, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/feedback'})
time.sleep(4)

print('窗口宽:', ev('innerWidth'), flush=True)
print('菜单项:', ev("[...document.querySelectorAll('.el-menu-item')].filter(x=>x.offsetParent).map(x=>x.innerText.trim())"), flush=True)
print('菜单是否溢出(裁切):', ev("""(() => { const m = document.querySelector('.header-menu');
  if (!m) return 'no-menu';
  return { scrollW: m.scrollWidth, clientW: m.clientWidth, overflow: getComputedStyle(m).overflowX,
           canvasW: document.querySelector('.header-content').scrollWidth } })()"""), flush=True)
print('管理工作台可见:', ev("""(() => { const it = [...document.querySelectorAll('.el-menu-item')].find(x=>x.innerText.includes('管理工作台'));
  if (!it) return 'not-found';
  const r = it.getBoundingClientRect();
  return { left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), visible: r.right <= innerWidth && r.left >= 0 } })()"""), flush=True)
shot('demo_narrow_feedback.png')

print('点击管理工作台:', ev("""new Promise(res => {
  const it = [...document.querySelectorAll('.el-menu-item')].find(x => x.innerText.includes('管理工作台'));
  if (!it) { res('not-found'); return }
  it.click();
  const t0 = performance.now();
  const tick = () => {
    if (location.pathname === '/admin') res('已切到 ' + location.pathname + ' 用时 ' + Math.round(performance.now()-t0) + 'ms');
    else if (performance.now() - t0 > 5000) res('超时仍在 ' + location.pathname);
    else requestAnimationFrame(tick);
  };
  tick();
})""", True), flush=True)
time.sleep(3)
shot('demo_narrow_admin.png')
