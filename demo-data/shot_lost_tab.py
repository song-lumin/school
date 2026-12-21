# -*- coding: utf-8 -*-
"""截图：在站清单不含丢失件 + 新增「丢失物品」页签"""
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
     {'width': 1360, 'height': 720, 'deviceScaleFactor': 2, 'mobile': False})
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.5)

print('页签:', ev("[...document.querySelectorAll('.el-tabs__item')].map(x=>x.innerText.trim())"), flush=True)
print('在站清单行:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
  return [...t.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).map(r=>{ const c=r.querySelectorAll('.cell');
    return (c[0]?c[0].innerText.trim():'')+':'+(c[2]?c[2].innerText.split('\\n')[0].trim():''); }); })()"""), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_point_onsite_pure.png', 'wb').write(base64.b64decode(r['data']))

ev("""(() => { const tab=[...document.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.includes('丢失物品'));
  if(tab) tab.click(); return !!tab })()""")
time.sleep(1.2)
print('丢失页签行:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null);
  if(!t.length) return 'none';
  return [...t[0].querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).map(r=>{ const c=r.querySelectorAll('.cell');
    return (c[0]?c[0].innerText.trim():'')+'/'+(c[2]?c[2].innerText.split('\\n')[0].trim():'')+'/'+(c[4]?c[4].innerText.trim():'')+'/'+(c[5]?c[5].innerText.trim():''); }); })()"""), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_point_lost_tab.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)

ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
