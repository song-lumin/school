# -*- coding: utf-8 -*-
"""截图：管理工作台「丢失管理」页签（找回已移除，只剩处置积分）"""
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
     {'width': 1360, 'height': 620, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin'})
time.sleep(4.0)
ev("""(() => { const tab=[...document.querySelectorAll('#pane-dashboard, .el-tabs__item')].find(x=>x.innerText.trim()==='丢失管理'); if(tab) tab.click(); return !!tab })()""")
time.sleep(1.6)
print('页签头:', ev("[...document.querySelectorAll('.lost-bar')].map(x=>x.innerText.replace(/\\n/g,' | '))"), flush=True)
print('行内容:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
  if(!t) return 'none';
  return [...t.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).map(r=>r.innerText.replace(/\\n/g,' / ').slice(0,90)); })()"""), flush=True)
print('仍含「找回」按钮:', ev("[...document.querySelectorAll('.el-table button')].filter(b=>b.innerText.trim()==='找回').length"), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_admin_lost_credit_only.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)

ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
