# -*- coding: utf-8 -*-
"""管理工作台逐页签点击巡检：每切一个页签看是否出内容、有没有报错、要多久"""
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
errors = []


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})
        if msg.get('method') == 'Runtime.consoleAPICalled' and msg['params'].get('type') == 'error':
            errors.append('console: ' + ' | '.join(
                str(a.get('value', a.get('description', ''))) for a in msg['params'].get('args', []))[:180])
        if msg.get('method') == 'Runtime.exceptionThrown':
            d = msg['params']['exceptionDetails']
            errors.append('exception: ' + str(d.get('exception', {}).get('description', d.get('text')))[:180])


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})

d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin'})
time.sleep(4)

TABS = ev("[...document.querySelectorAll('.el-tabs__item')].map(x=>x.innerText.trim())")
print('页签:', TABS, flush=True)

for idx in range(len(TABS)):
    errors.clear()
    t0 = time.time()
    ev("""(() => { const tabs = [...document.querySelectorAll('.el-tabs__item')];
      tabs[%d].click(); return true })()""" % idx)
    time.sleep(2.2)
    body = ev("(document.activeElement.closest('.el-tab-pane') ? '' : '') + (document.querySelector('.el-tab-pane:not([style*=\"display: none\"])') ? document.querySelector('.el-tab-pane:not([style*=\"display: none\"])').innerText.length : -1)")
    print('%-10s 耗时%4dms 内容字数=%-5s %s' % (TABS[idx], int((time.time() - t0) * 1000), body,
          ('| ' + ' ; '.join(set(errors))[:200]) if errors else ''), flush=True)
