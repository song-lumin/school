# -*- coding: utf-8 -*-
"""截图：点位工作台「丢失物品」筛选条（全部/丢失/已找回 + 分类）"""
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
     {'width': 1360, 'height': 620, 'deviceScaleFactor': 2, 'mobile': False})
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.5)

# 切到「体育馆」站点（丢失件 21 / 203 都在这里）
print('当前站点:', ev("""(() => { const el=document.querySelector('.el-select__selected-item, #pointSelect');
  return el? el.innerText.trim() : [...document.querySelectorAll('.el-select')].map(s=>s.innerText.trim()); })()"""), flush=True)
if not ev("document.body.innerText.includes('体育馆失物招领处')"):
    pass
else:
    # 若当前不是体育馆，点开下拉选它
    print('page point:', ev("""(() => {
      const s=[...document.querySelectorAll('.el-select')].find(x=>x.innerText.includes('失物招领处'));
      return s? s.innerText.trim().split('\\n')[0] : 'no-select'; })()"""), flush=True)

for _ in range(3):
    if ev("[...document.querySelectorAll('.el-tabs__item')].some(x=>x.innerText.includes('丢失物品') && x.classList.contains('is-active'))"):
        break
    ev("""(() => { const tab=[...document.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.includes('丢失物品'));
      if(tab) tab.click(); return !!tab })()""")
    time.sleep(1.5)
time.sleep(1.0)
print('页签:', ev("[...document.querySelectorAll('.el-tabs__item')].map(x=>x.innerText.trim()+(x.classList.contains('is-active')?'*':''))"), flush=True)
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
