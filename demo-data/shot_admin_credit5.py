# -*- coding: utf-8 -*-
"""无需回滚的工单（5号，判成丢失待查）：管理员点进来应能直接看到预填说明并确认"""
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
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes&dispute=5'})
time.sleep(6.0)
print('url=', ev('location.href'), flush=True)
print(ev("""(() => {
  const dlg = [...document.querySelectorAll('.el-dialog')].find(d => d.offsetParent !== null);
  if (!dlg) return 'no-dialog';
  const note = dlg.querySelector('textarea');
  const desc = dlg.querySelector('.el-descriptions');
  return 'title=' + dlg.querySelector('.el-dialog__title').innerText
    + ' | verdict=' + (desc ? desc.innerText.replace(/\\s+/g, ' ') : '-')
    + ' | note=' + (note ? JSON.stringify(note.value) : 'none');
})()"""), flush=True)
shot('demo_admin_credit_dialog_no_rollback.png')
