# -*- coding: utf-8 -*-
"""截图：体育馆站点的丢失物品筛选（丢失 1 / 已找回 1）"""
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
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.5)

print('站点控件:', ev("""(() => { const s=[...document.querySelectorAll('.el-select')];
  return s.map(x=>x.innerText.trim().slice(0,20)); })()"""), flush=True)

# 打开站点下拉
ev("""(() => { const s=[...document.querySelectorAll('.el-select')].find(x=>x.innerText.includes('失物招领'));
  if(!s) return false; const w=s.querySelector('.el-input__wrapper')||s; w.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  const inp=s.querySelector('input'); if(inp) inp.click(); return true; })()""")
time.sleep(1.2)
print('下拉项:', ev("""(() => { const items=[...document.querySelectorAll('.el-select-dropdown__item')].filter(x=>x.offsetParent!==null);
  return items.map(x=>x.innerText.trim()); })()"""), flush=True)
ok = ev("""(() => { const it=[...document.querySelectorAll('.el-select-dropdown__item')].filter(x=>x.offsetParent!==null)
    .find(x=>x.innerText.includes('体育馆')); if(!it) return false; it.dispatchEvent(new MouseEvent('click',{bubbles:true})); return true; })()""")
print('选体育馆:', ok, flush=True)
time.sleep(2.0)
print('选中后:', ev("""(() => { const s=[...document.querySelectorAll('.el-select')].find(x=>x.innerText.includes('失物招领'));
  return s? s.innerText.trim().slice(0,24) : 'none'; })()"""), flush=True)

for _ in range(3):
    if ev("[...document.querySelectorAll('.el-tabs__item')].some(x=>x.innerText.includes('丢失物品') && x.classList.contains('is-active'))"):
        break
    ev("""(() => { const tab=[...document.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.includes('丢失物品'));
      if(tab) tab.click(); return !!tab })()""")
    time.sleep(1.5)
time.sleep(1.2)
print('筛选条:', ev("""(() => { const bar=[...document.querySelectorAll('.filter-bar')].find(x=>x.offsetParent!==null);
  return bar? bar.innerText.replace(/\\n/g,' | ') : 'none'; })()"""), flush=True)
print('行:', ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
  return [...t.querySelectorAll('.el-table__row')].filter(r=>r.offsetParent!==null).map(r=>r.innerText.replace(/\\n/g,' / ')); })()"""), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_point_lost_filter.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)

ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
