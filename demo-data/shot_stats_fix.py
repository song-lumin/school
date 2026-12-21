# -*- coding: utf-8 -*-
"""改后截图：站点卡片口径说明 / 学生活动中心站（原相减矛盾） / 仪表盘全校口径"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

PICK = """(function(label){
  const poppers = [...document.querySelectorAll('.el-popper')].filter(p => p.offsetParent !== null && getComputedStyle(p).visibility !== 'hidden');
  const last = poppers[poppers.length - 1];
  if (!last) return 'no-popper';
  const items = [...last.querySelectorAll('.el-select-dropdown__item')];
  const hit = items.find(e => e.textContent.trim() === label);
  if (!hit) return 'no-hit';
  hit.click(); return 'picked';
})(%s)"""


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
print('note=', ev("(document.querySelector('.stats-note')||{}).innerText"), flush=True)
shot('demo_stats_point.png')

ev("""(() => { const s = document.querySelector('.card-header .el-select input'); s.focus(); s.click(); return 1; })()""")
time.sleep(0.9)
print(ev(PICK % json.dumps('学生活动中心站点', ensure_ascii=False)), flush=True)
time.sleep(2.6)
print('msg-center page=', ev("(document.querySelector('.stats-note')||{}).innerText"), flush=True)
shot('demo_stats_point2.png')

send('Page.navigate', {'url': 'http://localhost/admin'})
time.sleep(4.5)
print('dash cards=', ev("""(() => [...document.querySelectorAll('.stat-card')].filter(c=>c.offsetParent).map(c=>c.innerText.replace(/\\n/g,' / ')).join(' ; '))()"""), flush=True)
shot('demo_stats_admin.png')
