# -*- coding: utf-8 -*-
"""截图：丢失工单走积分处置 + 丢失管理两态"""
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
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes&dispute=5'})
time.sleep(5.5)
print('rows=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_disputes.png')

# 打开工单 5 的积分处置弹窗（和别的纠纷同一个入口）
print(ev("""(() => {
  const rows = [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent);
  const row = rows.find(r => r.innerText.includes('黑色智能手机'));
  const b = row ? [...row.querySelectorAll('button')].find(x => x.textContent.includes('处置积分')) : null;
  if (!b) return 'no-btn'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(1.5)
print('note=', ev("""(() => { const t = document.querySelector('.el-textarea__inner, textarea');
  return t ? t.value : 'no-textarea'; })()"""), flush=True)
shot('demo_lost_credit_dialog.png')

# 确认 → 结案通过
print(ev("""(() => {
  const b = [...document.querySelectorAll('.el-dialog__footer button, .el-dialog button')]
    .find(x => x.textContent.includes('确认处置'));
  if (!b) return 'no-ok'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(2.6)
print('after=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_credit_done.png')

# 丢失管理
print(ev("""(() => {
  const tab = [...document.querySelectorAll('.el-tabs__item')].find(t => t.textContent.trim() === '丢失管理');
  if (!tab) return 'no-tab'; tab.click(); return 'clicked';
})()"""), flush=True)
time.sleep(2.4)
print('lost=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_manage_pending.png')

print(ev("""(() => {
  const r = [...document.querySelectorAll('.lost-bar .el-radio-button__inner')].find(x => x.textContent.includes('已找回'));
  if (!r) return 'no-radio'; r.click(); return 'clicked';
})()"""), flush=True)
time.sleep(1.8)
shot('demo_lost_manage_recovered.png')
