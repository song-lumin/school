# -*- coding: utf-8 -*-
"""复现登录：看前端是否报错、点登录有没有发出请求"""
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
        if msg.get('method') in ('Runtime.exceptionThrown', 'Runtime.consoleAPICalled', 'Log.entryAdded'):
            events.append(msg)


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Log.enable', {})
send('Page.enable', {})
send('Network.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1280, 'height': 860, 'deviceScaleFactor': 1, 'mobile': False})
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(4)

print('页面标题:', ev('document.title'), flush=True)
print('#app 子节点数:', ev("document.querySelector('#app') ? document.querySelector('#app').children.length : 'no app'"), flush=True)
print('登录按钮:', ev("[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).join(' | ')"), flush=True)
print('输入框数量:', ev("document.querySelectorAll('.el-input__inner').length"), flush=True)

r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\diag_login.png', 'wb').write(base64.b64decode(r['data']))

# 填表单并点登录
ev("""(() => {
  const inputs = [...document.querySelectorAll('.el-input__inner')];
  const setVal = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
  if (inputs[0]) setVal(inputs[0], 'admin');
  if (inputs[1]) setVal(inputs[1], '123456');
  return inputs.length;
})()""")
time.sleep(0.5)
print('点登录:', ev("""(() => { const b = [...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));
  if(!b) return 'no-btn'; b.click(); return 'clicked' })()"""), flush=True)
time.sleep(3)
print('点击后路径:', ev('location.pathname + location.search'), flush=True)
print('提示消息:', ev("[...document.querySelectorAll('.el-message')].map(m=>m.innerText.trim()).join(' || ') || 'none'"), flush=True)
print('--- 前端异常 ---', flush=True)
for e in events:
    if e['method'] == 'Runtime.exceptionThrown':
        print('EXCEPTION:', json.dumps(e['params']['exceptionDetails'].get('text'), ensure_ascii=False),
              json.dumps(str(e['params']['exceptionDetails'].get('exception', {}).get('description', ''))[:300], ensure_ascii=False), flush=True)
    elif e['method'] == 'Log.entryAdded' and e['params']['entry']['level'] in ('error', 'warning'):
        print('LOG', e['params']['entry']['level'], ':', e['params']['entry']['text'][:160], flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + '\\diag_login_after.png', 'wb').write(base64.b64decode(r['data']))
print('done', flush=True)
