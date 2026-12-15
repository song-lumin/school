# -*- coding: utf-8 -*-
"""量一下寻物启事卡片的实际宽度与网格结构"""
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


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 1, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/notices'})
time.sleep(4)

print('grid style:', ev("(() => { const g=document.querySelector('.notice-grid'); if(!g) return 'no grid'; const cs=getComputedStyle(g); return cs.gridTemplateColumns + ' | display=' + cs.display; })()"), flush=True)
print('cards:', ev("""(() => {
  const cards = [...document.querySelectorAll('.card-wrap')];
  return cards.length + ' :: ' + cards.map(c => {
    const r = c.getBoundingClientRect();
    const img = c.querySelector('.el-image, .visual-fallback');
    const ir = img ? img.getBoundingClientRect() : null;
    return `[w=${Math.round(r.width)} x=${Math.round(r.x)} y=${Math.round(r.y)} img=${ir?Math.round(ir.width)+'x'+Math.round(ir.height):'-'}]`;
  }).join(' ');
})()"""), flush=True)
print('inner widths:', ev("""(() => {
  const first = document.querySelector('.card-wrap .notice-card');
  const v = document.querySelector('.card-wrap .notice-visual');
  return 'card=' + Math.round(first.getBoundingClientRect().width) + ' visual=' + Math.round(v.getBoundingClientRect().width) + ' visualH=' + Math.round(v.getBoundingClientRect().height) + ' imgEl=' + (document.querySelector('.notice-visual .el-image') ? Math.round(document.querySelector('.notice-visual .el-image').getBoundingClientRect().width) : 'none');
})()"""), flush=True)
