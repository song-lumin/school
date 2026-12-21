# -*- coding: utf-8 -*-
"""管理工作台页签巡检 v2：用 offsetParent 判断可见格板"""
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

TOPS = """(() => [...document.querySelectorAll('.el-tabs__nav')].filter(n => n.offsetParent !== null)
  .map(n => [...n.querySelectorAll('.el-tabs__item')].map(x => x.innerText.trim()))[0] || [])()"""
TABS = ev(TOPS)
print('顶层页签:', TABS, flush=True)

VISIBLE = """(() => { const ps = [...document.querySelectorAll('.el-tab-pane')].filter(p => p.offsetParent !== null);
  return ps.map(p => p.innerText.length) })()"""
ROWS = """(() => { const t = [...document.querySelectorAll('.el-table')].filter(x => x.offsetParent !== null)[0];
  return t ? t.querySelectorAll('.el-table__row').length : -1 })()"""

for idx in range(len(TABS)):
    errors.clear()
    t0 = time.time()
    ev("""(() => { const nav = [...document.querySelectorAll('.el-tabs__nav')].filter(n => n.offsetParent !== null)[0];
      nav.querySelectorAll('.el-tabs__item')[%d].click(); return true })()""" % idx)
    time.sleep(1.0)
    mid = ev(VISIBLE)
    time.sleep(2.0)
    rows = ev(ROWS)
    print('%-10s 1s后可见格板字数=%-14s 3s后首表行数=%-4s %s' % (
        TABS[idx], str(mid), rows, ('| ' + ' ; '.join(set(errors))[:220]) if errors else ''), flush=True)
