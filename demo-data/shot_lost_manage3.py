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

# 带单号的 URL：onMounted 会把状态筛选设成「待积分处置」，热搜工单 5，且丢失类不再弹积分框
send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes&dispute=5'})
time.sleep(5.5)
print('rows=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
print('dialog=', ev("(() => document.querySelector('.el-dialog__wrapper') ? 'open' : 'none')()"), flush=True)
shot('demo_lost_disputes.png')

print(ev("""(() => {
  const b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('确认丢失'));
  if (!b) return 'no-btn'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(1.5)
shot('demo_lost_confirm_dialog.png')
print(ev("""(() => {
  const b = document.querySelector('.el-message-box__btns .el-button--primary');
  if (!b) return 'no-ok'; b.click(); return 'clicked';
})()"""), flush=True)
time.sleep(2.8)
print('after=', ev("""(() => [...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent)
  .map(r=>r.innerText.replace(/\\n/g,' | ')).join(' ;; '))()"""), flush=True)
shot('demo_lost_confirmed.png')
