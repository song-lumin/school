# -*- coding: utf-8 -*-
"""截图 2：申诉工单筛「待积分处置」里的丢失单 + 一键结案"""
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

send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes'})
time.sleep(4.5)
# 状态下拉设为「待积分处置」
print(ev("""(() => {
  const inp = [...document.querySelectorAll('input')].find(i => i.placeholder === '状态');
  if (!inp) return 'no-input';
  inp.focus(); inp.click(); return 'opened';
})()"""), flush=True)
time.sleep(1.0)
print(ev("""(() => {
  const poppers = [...document.querySelectorAll('.el-popper')].filter(p => p.offsetParent !== null);
  const last = poppers[poppers.length - 1];
  if (!last) return 'no-popper';
  const it = [...last.querySelectorAll('.el-select-dropdown__item')]
    .find(e => e.textContent.includes('待积分处置'));
  if (!it) return 'no-hit';
  it.click(); return 'picked';
})()"""), flush=True)
time.sleep(1.0)
print(ev("""(() => {
  const b = [...document.querySelectorAll('button')].find(x => x.textContent.trim() === '查询');
  if (!b) return 'no-query'; b.click(); return 'queried';
})()"""), flush=True)
time.sleep(2.4)
print('rows=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_disputes.png')

print(ev("""(() => {
  const b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('确认丢失'));
  if (!b) return 'no-btn'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(1.4)
shot('demo_lost_confirm_dialog.png')
print(ev("""(() => {
  const b = document.querySelector('.el-message-box__btns .el-button--primary');
  if (!b) return 'no-ok'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(2.6)
print('after=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_confirmed.png')
