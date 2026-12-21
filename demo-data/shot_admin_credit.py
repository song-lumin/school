# -*- coding: utf-8 -*-
"""系统管理员：点位工作台纠纷核验页出现「处置积分」，点进去自动打开处置弹窗"""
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
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.5)

print(ev("""(() => {
  const t = [...document.querySelectorAll('.el-tabs__item')].find(e => e.textContent.includes('纠纷'));
  if (t) { t.click(); return 'tab-clicked'; }
  return 'no-tab';
})()"""), flush=True)
time.sleep(3.0)

print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const btns = [...tables[0].querySelectorAll('tbody button')].map(b => b.innerText.trim());
  return 'buttons=' + JSON.stringify(btns);
})()"""), flush=True)
shot('demo_admin_point_dispute_credit.png')

print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const b = [...tables[0].querySelectorAll('tbody button')].find(x => x.innerText.trim() === '处置积分');
  if (!b) return 'no-btn';
  b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(5.0)
print('url=', ev('location.href'), flush=True)

print(ev("""(() => {
  const dlg = [...document.querySelectorAll('.el-dialog')].find(d => d.offsetParent !== null);
  if (!dlg) return 'no-dialog';
  const head = dlg.querySelector('.el-dialog__title');
  const note = dlg.querySelector('textarea');
  const radios = [...dlg.querySelectorAll('.el-radio')].map(r => r.innerText.trim());
  return 'title=' + (head ? head.innerText : '') + ' | activeTab=' + (document.querySelector('.el-tabs__item.is-active') || {}).innerText
    + ' | radios=' + JSON.stringify(radios) + ' | note=' + (note ? JSON.stringify(note.value) : 'none');
})()"""), flush=True)
shot('demo_admin_credit_dialog.png')
