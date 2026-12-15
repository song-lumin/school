# -*- coding: utf-8 -*-
"""截图：寻物启事列表 / 第二页 / 下架详情"""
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
    with open(OUT + '\\' + name, 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})
d = login('user1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

send('Page.navigate', {'url': 'http://localhost/notices'})
time.sleep(3.0)
shot('demo_notices.png')

ev("""(() => {
  const btns = [...document.querySelectorAll('.el-pager li')];
  const p2 = btns.find(b => b.textContent.trim() === '2');
  if (p2) p2.click();
  return p2 ? 'clicked-p2' : 'no-p2';
})()""")
time.sleep(2.0)
print(ev("[...document.querySelectorAll('.global-count,.notice-title')].map(e=>e.textContent.trim()).slice(0,4).join(' | ')"), flush=True)
shot('demo_notices_p2.png')

send('Page.navigate', {'url': 'http://localhost/notices/10'})
time.sleep(3.0)
print(ev("""(() => {
  const alerts = [...document.querySelectorAll('.el-alert__title')].map(e => e.textContent.trim());
  const chip = [...document.querySelectorAll('.status-chip')].map(e => e.textContent.trim());
  return 'chip=' + chip.join('/') + ' alerts=' + alerts.join(' || ');
})()"""), flush=True)
shot('demo_notice_takedown.png')
