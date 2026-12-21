# -*- coding: utf-8 -*-
"""验证点位纠纷证据缩略图 + 点击放大预览"""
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
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(3.5)

print(ev("""(() => {
  const t = [...document.querySelectorAll('.el-tabs__item')].find(e => e.textContent.includes('纠纷'));
  if (t) t.click();
  return t ? 'tab-clicked' : 'no-tab';
})()"""), flush=True)
time.sleep(2.5)

print(ev("""(() => {
  const imgs = [...document.querySelectorAll('.el-table__body img')];
  return 'thumbs=' + imgs.length + ' first=' + (imgs[0] ? imgs[0].getAttribute('src') : 'none') +
         ' natural=' + (imgs[0] ? imgs[0].naturalWidth : 0);
})()"""), flush=True)
shot('demo_point_evidence.png')

print(ev("""(() => {
  const wrap = document.querySelector('.el-table__body .el-image');
  if (!wrap) return 'no-image';
  const img = wrap.querySelector('img');
  if (img) img.click(); else wrap.click();
  return 'clicked';
})()"""), flush=True)
time.sleep(1.6)
print(ev("""(() => {
  const viewer = document.querySelector('.el-image-viewer__wrapper');
  if (!viewer) return 'no-viewer';
  const big = viewer.querySelector('img');
  return 'viewer=yes size=' + (big ? big.naturalWidth + 'x' + big.naturalHeight : 'none');
})()"""), flush=True)
shot('demo_evidence_preview.png')
