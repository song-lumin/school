# -*- coding: utf-8 -*-
"""清理后复测：新开一个页测管理台加载与页签切换，测完自己关闭"""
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
    info = json.loads(r.read().decode('utf-8'))
ws = create_connection(info['webSocketDebuggerUrl'], timeout=40)
MY_ID = info['id']
i = [0]


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


t0 = time.time()
send('Runtime.enable', {})
send('Page.enable', {})
d = login('admin')
t_api = time.time() - t0
print('登录接口 %.0f ms' % (t_api * 1000), flush=True)

t0 = time.time()
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/admin'})

# 等到页面出现页签
res = ev("""new Promise(res => { const t0 = performance.now();
  const tick = () => { if (document.querySelectorAll('.el-tabs__item').length > 3)
      res(Math.round(performance.now() - t0)); else if (performance.now() - t0 > 8000) res(-1);
      else requestAnimationFrame(tick) }; tick() })""", True)
print('打开管理工作台到页签出现: %s ms' % res, flush=True)

time.sleep(1.5)
for name in ('申诉工单', '丢失管理', '积分管理'):
    t = time.time()
    ev("""(() => { const nav = [...document.querySelectorAll('.el-tabs__nav')].filter(n=>n.offsetParent!==null)[0];
      [...nav.querySelectorAll('.el-tabs__item')].find(x=>x.innerText.trim()==='%s').click(); return 1 })()""" % name)
    time.sleep(0.8)
    print('切到「%s」后 0.8s 内表格行数=%s' % (name, ev("""(() => { const t=[...document.querySelectorAll('.el-table')].filter(x=>x.offsetParent!==null)[0];
      return t ? t.querySelectorAll('.el-table__row').length : -1 })()"""), ), flush=True)

ws.close()
try:
    req = urllib.request.Request(CDP + '/json/close/' + MY_ID, method='PUT')
    urllib.request.urlopen(req, timeout=8).read()
    print('测试页已关闭', flush=True)
except Exception as e:
    print('关闭测试页失败:', e, flush=True)
