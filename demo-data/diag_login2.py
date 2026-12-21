# -*- coding: utf-8 -*-
"""未登录状态复现登录：清 localStorage -> /login -> 提交"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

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
        if msg.get('method') in ('Runtime.exceptionThrown', 'Log.entryAdded'):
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

print('路径:', ev('location.pathname'), flush=True)
print('输入框:', ev("document.querySelectorAll('.el-input__inner').length"), flush=True)
print('按钮:', ev("[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).join(' | ')"), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\diag_login_page.png', 'wb').write(base64.b64decode(r['data']))

ev("""(() => {
  const inputs = [...document.querySelectorAll('.el-input__inner')];
  const setVal = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
  if (inputs[0]) setVal(inputs[0], 'admin');
  if (inputs[1]) setVal(inputs[1], '123456');
  return inputs.map(x=>x.value);
})()""")
time.sleep(0.4)
print('填值:', ev("[...document.querySelectorAll('.el-input__inner')].map(x=>x.value)"), flush=True)

r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\diag_login_filled.png', 'wb').write(base64.b64decode(r['data']))

print('点登录:', ev("""(() => {
  const btns = [...document.querySelectorAll('button')].filter(x => x.offsetParent);
  const b = btns.find(x => x.innerText.replace(/\\s/g,'') === '登录');
  if (!b) return 'no-btn: ' + btns.map(x=>x.innerText.trim()).join('/');
  b.click(); return 'clicked'
})()"""), flush=True)
time.sleep(3)
print('点击后路径:', ev('location.pathname'), flush=True)
print('提示:', ev("[...document.querySelectorAll('.el-message')].map(m=>m.innerText.trim()).join(' || ') || 'none'"), flush=True)
print('token 存在:', ev("!!localStorage.getItem('token')"), flush=True)
print('--- 前端异常/错误日志 ---', flush=True)
for e in events:
    if e['method'] == 'Runtime.exceptionThrown':
        d = e['params']['exceptionDetails']
        print('EXCEPTION:', d.get('text'), str(d.get('exception', {}).get('description', ''))[:200], flush=True)
    elif e['method'] == 'Log.entryAdded' and e['params']['entry']['level'] == 'error':
        print('LOG error:', e['params']['entry']['text'][:200], flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\diag_login_after.png', 'wb').write(base64.b64decode(r['data']))
print('done', flush=True)
