# -*- coding: utf-8 -*-
"""点「确认处置」验证无需回滚也能结案，并截图结案后的回执"""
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
print(ev("""(() => {
  const dlg = [...document.querySelectorAll('.el-dialog')].find(d => d.offsetParent !== null);
  if (!dlg) return 'no-dialog';
  const btn = [...dlg.querySelectorAll('.el-dialog__footer button')].find(b => b.innerText.includes('确认处置'));
  if (!btn) return 'no-confirm-btn';
  btn.click(); return 'clicked confirm';
})()"""), flush=True)
time.sleep(3.0)
print(ev("""(() => {
  const msg = [...document.querySelectorAll('.el-message--success')].map(e => e.innerText.trim()).join('/');
  const dlgOpen = !!([...document.querySelectorAll('.el-dialog')].find(d => d.offsetParent !== null));
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const rows = tables.length ? [...tables[0].querySelectorAll('tbody tr')].map(tr =>
      [...tr.querySelectorAll('td')].map(td => td.innerText.trim()).filter(Boolean).join(' | ')) : [];
  return 'toast=' + msg + ' | dialogOpen=' + dlgOpen + ' | rows=' + rows.length + ' || ' + rows.join(' || ').slice(0, 600);
})()"""), flush=True)
shot('demo_admin_credit_done.png')
