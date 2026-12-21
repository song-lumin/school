# -*- coding: utf-8 -*-
"""补截图：我的认领里「黑色智能手机」那行显示已找回提示（滚到底部）"""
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
     {'width': 1360, 'height': 700, 'deviceScaleFactor': 2, 'mobile': False})
d = login('user9')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.clear();localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/claims'})
time.sleep(4.2)
# 滚到第三行（黑色智能手机）附近
print('scroll:', ev("""(() => { const rows=[...document.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null);
  const target=rows.find(r=>r.innerText.includes('黑色智能手机'));
  if(!target) return 'no-row';
  target.scrollIntoView({block:'center'});
  window.scrollBy(0,-180);
  return target.innerText.replace(/\\n/g,' / ').slice(0,140); })()"""), flush=True)
time.sleep(0.8)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_claim_item_lost_hint.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)
ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
