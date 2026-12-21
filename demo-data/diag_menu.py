# -*- coding: utf-8 -*-
"""诊断：窄屏下 el-menu 的 flex-wrap 是否真的生效"""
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


def ev(e):
    return send('Runtime.evaluate', {'expression': e, 'returnByValue': True}).get('result', {}).get('value')


send('Emulation.setDeviceMetricsOverride', {'width': 445, 'height': 760, 'deviceScaleFactor': 1, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/feedback'})
time.sleep(4)

print(ev("""(() => {
  const menu = document.querySelector('.header-menu .el-menu') || document.querySelector('.el-menu');
  if (!menu) return 'no menu';
  const cs = getComputedStyle(menu);
  const items = [...menu.querySelectorAll('.el-menu-item')];
  return {
    cls: menu.className,
    display: cs.display, flexWrap: cs.flexWrap, width: cs.width,
    overflow: cs.overflow,
    menuScrollW: menu.scrollWidth, menuClientW: menu.clientWidth,
    itemTops: items.map(x => Math.round(x.getBoundingClientRect().top)),
    itemRights: items.map(x => Math.round(x.getBoundingClientRect().right))
  };
})()"""), flush=True)
