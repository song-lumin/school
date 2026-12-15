# -*- coding: utf-8 -*-
"""截导航条（user1 / admin）确认消息中心贴最右"""
import base64
import json
import time
import urllib.request

from PIL import Image
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\tmp'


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
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True})
    return r.get('result', {}).get('value')


import os
os.makedirs(OUT, exist_ok=True)
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})

for u in ['user1', 'admin']:
    d = login(u)
    send('Page.navigate', {'url': 'http://localhost/login'})
    time.sleep(1.6)
    ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
        json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
    send('Page.navigate', {'url': 'http://localhost/home'})
    time.sleep(3)
    pos = ev("""(() => {
      const m = document.querySelector('.menu-messages'); const h = document.querySelector('.header-right');
      if (!m) return 'no menu';
      const a = m.getBoundingClientRect(), b = h.getBoundingClientRect();
      return JSON.stringify({msgLeft: Math.round(a.left), msgRight: Math.round(a.right), rightPanelLeft: Math.round(b.left), gap: Math.round(b.left - a.right)});
    })()""")
    print(u, pos, flush=True)
    shot = send('Page.captureScreenshot', {'format': 'png', 'clip': {'x': 0, 'y': 0, 'width': 1440, 'height': 130, 'scale': 2}})
    raw = base64.b64decode(shot['data'])
    fp = os.path.join(OUT, 'nav-%s.png' % u)
    open(fp, 'wb').write(raw)
    im = Image.open(fp)
    im.resize((1200, int(im.height * 1200 / im.width)), Image.LANCZOS).save(fp)
    print('saved', fp, flush=True)
