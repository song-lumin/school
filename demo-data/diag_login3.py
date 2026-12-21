# -*- coding: utf-8 -*-
"""深挖：登录后 push 是否发出、有没有 chunk 404、路径变化序列"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'

req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=40)
i = [0]
events = []


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})
        events.append(msg)


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Log.enable', {})
send('Network.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 445, 'height': 760, 'deviceScaleFactor': 2, 'mobile': False})

send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev('localStorage.clear()')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(4)
events.clear()

ev("""(() => {
  const inputs = [...document.querySelectorAll('.el-input__inner')];
  const setVal = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
  setVal(inputs[0], 'admin'); setVal(inputs[1], '123456'); return 'filled' })()""")
time.sleep(0.3)
print('click:', ev("""(() => { const b = [...document.querySelectorAll('button')].filter(x=>x.offsetParent).find(x => x.innerText.replace(/\\s/g,'') === '登录'); b.click(); return 'ok' })()"""), flush=True)

for t in (0.4, 1.0, 2.0, 3.5):
    time.sleep(t if t == 0.4 else 0.6)
    print('path@', t, '=', ev('location.pathname'), flush=True)

print('token:', ev("!!localStorage.getItem('token')"), flush=True)
print('user:', ev("localStorage.getItem('user') ? 'set' : 'null'"), flush=True)
print('--- 网络错误/失败请求 ---', flush=True)
bad = []
for e in events:
    if e['method'] == 'Network.responseReceived':
        r = e['params']['response']
        if r['status'] >= 400:
            bad.append('%s %s' % (r['status'], r['url'].split('/')[-1]))
    if e['method'] in ('Runtime.exceptionThrown',):
        d = e['params']['exceptionDetails']
        bad.append('EXCEPTION ' + str(d.get('exception', {}).get('description', d.get('text')))[:200])
    if e['method'] == 'Log.entryAdded' and e['params']['entry']['level'] == 'error':
        bad.append('LOG ' + e['params']['entry']['text'][:200])
print('\n'.join(bad) if bad else '无', flush=True)
