# -*- coding: utf-8 -*-
"""截图：丢失管理「找到」页签，工单待处置的无处罚结论显示「确认·结案」一键按钮"""
import base64, json, time, urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'


def login(u):
    r = urllib.request.Request(API + '/auth/login',
                               data=json.dumps({'username': u, 'password': '123456'}).encode(), method='POST')
    r.add_header('Content-Type', 'application/json;charset=UTF-8')
    return json.loads(urllib.request.urlopen(r).read().decode())['data']


info = json.loads(urllib.request.urlopen(
    urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')).read().decode())
ws = create_connection(info['webSocketDebuggerUrl'], timeout=40)
MY = info['id']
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


send('Runtime.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride',
     {'width': 1360, 'height': 560, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin?tab=lost'})
time.sleep(4.5)
for _ in range(3):
    if ev("!!document.querySelector('.lost-bar')"):
        break
    ev("""(() => { const t=[...document.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.includes('丢失')); if(t) t.click(); return t?t.innerText.trim():'none'; })()""")
    time.sleep(2.0)
print('lost-bar:', ev("!!document.querySelector('.lost-bar')"), flush=True)
ev("""(() => { const b=[...document.querySelectorAll('.el-radio-button__inner')].find(x=>x.innerText.trim().startsWith('找到')); if(b) b.click(); })()""")
time.sleep(1.8)
print('表数', ev("document.querySelectorAll('.el-table').length"),
      '行数', ev("document.querySelectorAll('.el-table__row').length"), flush=True)
print('行:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')][0];
 return t ? [...t.querySelectorAll('.el-table__row')].map(r=>r.innerText.split('\\n')[0]) : 'no-table'; })()"""), flush=True)
print('操作列:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')][0];
 return t ? [...t.querySelectorAll('.el-table__row')].map(r=>{const c=r.querySelector('.el-table__cell:last-child'); return c?c.innerText.trim().replace(/\\n/g,'|'):'-'; }) : 'no-table'; })()"""), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_admin_lost_oneclick.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)
ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
