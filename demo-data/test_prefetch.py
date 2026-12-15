# -*- coding: utf-8 -*-
"""确认：首页停留后会自动预取管理工作台代码包，且页面无报错"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'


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


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Network.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/home'})
time.sleep(5)

print('页面标题:', ev('document.title'), flush=True)
print('首页卡片数:', ev("document.querySelectorAll('.notice-card, .item-card, .found-card').length"), flush=True)
print('已预取的管理工作台包:', ev("""(() => performance.getEntriesByType('resource')
  .filter(e => e.name.includes('AdminView'))
  .map(e => e.name.split('/').pop() + ' ' + Math.round(e.duration) + 'ms') )()"""), flush=True)
print('预取的点位工作台包:', ev("""(() => performance.getEntriesByType('resource')
  .filter(e => e.name.includes('PointAdminView')).map(e => e.name.split('/').pop()))()"""), flush=True)
print('脚本报错:', ev("window.__vueErrors ? window.__vueErrors.length : 'none'"), flush=True)
