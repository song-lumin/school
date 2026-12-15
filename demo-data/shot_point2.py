# -*- coding: utf-8 -*-
"""重截站点工作台两页（状态标签修正后）"""
import base64
import json
import os
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

req = urllib.request.Request(API + '/auth/login',
                             data=json.dumps({'username': 'pointadmin1', 'password': '123456'}).encode('utf-8'),
                             method='POST')
req.add_header('Content-Type', 'application/json;charset=UTF-8')
with urllib.request.urlopen(req) as r:
    d = json.loads(r.read().decode('utf-8'))['data']

req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=25)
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


def shot(name):
    r = send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
    open(os.path.join(OUT, name + '.png'), 'wb').write(base64.b64decode(r['data']))
    print('SHOT', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 1.5, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4)
shot('03-point-admin-overview')
print('tab:', ev("""(() => {
  const items = [...document.querySelectorAll('.el-tabs__item')];
  const hit = items.find(e => e.textContent.includes('纠纷'));
  if (hit) { hit.click(); return 'ok:' + hit.textContent.trim(); }
  return 'nf';
})()"""), flush=True)
time.sleep(2.4)
shot('12-point-dispute-tab')
print('row19 status:', ev("""(() => {
  const rows = [...document.querySelectorAll('table tbody tr, .el-table__row')];
  for (const r of rows) if (r.textContent.includes('高等数学（第七版）教材（第二本）')) return r.textContent.replace(/\\s+/g,' ').slice(0, 120);
  return 'row not found';
})()"""), flush=True)
