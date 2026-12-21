# -*- coding: utf-8 -*-
"""复核点位工作台：说明只剩一行口径，丢失物品操作只「找回」「管理员下架」"""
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
    info = json.loads(r.read().decode('utf-8'))
ws = create_connection(info['webSocketDebuggerUrl'], timeout=40)
MY_ID = info['id']
i = [0]


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1360, 'height': 760, 'deviceScaleFactor': 2, 'mobile': False})
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.0)

print('说明行:', ev("[...document.querySelectorAll('.stats-note')].map(x=>x.innerText.trim())"), flush=True)
print('含等你收尾:', ev("document.body.innerText.includes('等你收尾')"), flush=True)
print('含确认丢失:', ev("document.body.innerText.includes('确认丢失')"), flush=True)
print('含线下自取:', ev("document.body.innerText.includes('线下自取')"), flush=True)
# 筛「丢失待查」看按钮
ev("""(() => { const inp=[...document.querySelectorAll('.el-select')].filter(x=>x.offsetParent!==null)[2];
  if(inp){ const w=inp.querySelector('.el-select__wrapper')||inp; w.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); } return 1 })()""")
time.sleep(1.2)
ev("""(() => { const op=[...document.querySelectorAll('.el-select-dropdown__item')].filter(x=>x.offsetParent!==null).find(x=>x.innerText.trim()==='丢失待查'); if(op) op.click(); return 1 })()""")
time.sleep(1.5)
print('丢失行按钮:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
  if(!t) return 'none';
  return [...t.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).map(r=>{
    const ops=[...r.querySelectorAll('button')].map(b=>b.innerText.trim());
    return ops.join('/'); }).join(' || ') })()"""), flush=True)

r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\demo_point_lost_buttons.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)

ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY_ID, method='PUT'), timeout=8).read()
except Exception:
    pass
