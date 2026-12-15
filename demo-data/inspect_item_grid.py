# -*- coding: utf-8 -*-
"""量失物招领列表卡片：卡片宽高、图片区、状态角标"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'

req = urllib.request.Request(API + '/auth/login',
                             data=json.dumps({'username': 'user1', 'password': '123456'}).encode('utf-8'),
                             method='POST')
req.add_header('Content-Type', 'application/json;charset=UTF-8')
with urllib.request.urlopen(req) as r:
    d = json.loads(r.read().decode('utf-8'))['data']

req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=20)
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


send('Emulation.setDeviceMetricsOverride', {'width': 1251, 'height': 700, 'deviceScaleFactor': 1, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/items'})
time.sleep(4)

print('grid:', ev("""(() => {
  const g = document.querySelector('.item-grid, .items-grid, .grid');
  if (!g) return 'no grid: ' + [...document.querySelectorAll('div')].slice(0,0).length;
  const cs = getComputedStyle(g);
  return (g.className || '') + ' | ' + cs.gridTemplateColumns + ' | ' + cs.display;
})()"""), flush=True)

print('cards:', ev("""(() => {
  const cards = [...document.querySelectorAll('.item-card, .item-wrap, .card-wrap')];
  return cards.length + ' :: ' + cards.slice(0, 8).map(c => {
    const r = c.getBoundingClientRect();
    const v = c.querySelector('.item-visual, .item-image, .visual, .el-image');
    const vr = v ? v.getBoundingClientRect() : null;
    const tag = c.querySelector('.item-status, .visual-status, .status-badge');
    const tr = tag ? tag.getBoundingClientRect() : null;
    return `[card ${Math.round(r.width)}x${Math.round(r.height)} y=${Math.round(r.y)} | vis ${vr?Math.round(vr.width)+'x'+Math.round(vr.height):'-'} | tag y=${tr?Math.round(tr.y - r.y):'-'}]`;
  }).join(' ');
})()"""), flush=True)
