# -*- coding: utf-8 -*-
"""抓 console.error 文本，确认登录后 push 为什么没执行"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'

req = urllib.request.Request(CDP + '/json/new?about:blank', method='PUT')
with urllib.request.urlopen(req) as r:
    ws = create_connection(json.loads(r.read().decode('utf-8'))['webSocketDebuggerUrl'], timeout=40)
i = [0]
cons = []


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})
        if msg.get('method') == 'Runtime.consoleAPICalled':
            cons.append(msg['params'])


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Page.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 445, 'height': 760, 'deviceScaleFactor': 2, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(2)
ev('localStorage.clear()')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(4)
cons.clear()

ev("""(() => { const inputs = [...document.querySelectorAll('.el-input__inner')];
  const setVal = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
  setVal(inputs[0], 'admin'); setVal(inputs[1], '123456'); return 'filled' })()""")
time.sleep(0.3)
ev("""(() => { const b = [...document.querySelectorAll('button')].filter(x=>x.offsetParent).find(x => x.innerText.replace(/\\s/g,'') === '登录'); b.click(); return 'ok' })()""")
time.sleep(4)

print('路径:', ev('location.pathname'), flush=True)
print('--- console 输出 ---', flush=True)
for c in cons:
    args = c.get('args', [])
    texts = []
    for a in args:
        texts.append(str(a.get('value', a.get('description', a.get('type', '')))))
    print(c.get('type'), ':', ' | '.join(texts)[:400], flush=True)
