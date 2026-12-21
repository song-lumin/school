# -*- coding: utf-8 -*-
"""量导航各项实际 x 坐标，确认消息中心与管理工作的视觉间距"""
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
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=30)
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


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.8)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/home'})
time.sleep(3.2)

print(ev("""(() => {
  const menu = document.querySelector('.header-menu');
  const mr = menu.getBoundingClientRect();
  const items = [...menu.querySelectorAll('.el-menu-item')].map(e => {
    const r = e.getBoundingClientRect();
    return e.textContent.trim().replace(/\\s+/g,'') + '@' + Math.round(r.left) + '-' + Math.round(r.right);
  });
  const right = document.querySelector('.header-right');
  const rr = right.getBoundingClientRect();
  const cs = getComputedStyle(menu);
  return 'menuBox=' + Math.round(mr.left) + '-' + Math.round(mr.right) +
    ' | rightBox=' + Math.round(rr.left) + '-' + Math.round(rr.right) +
    ' | menuFlex=' + cs.flex + ' | items: ' + items.join('  ');
})()"""), flush=True)
