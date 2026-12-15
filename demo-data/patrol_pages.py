# -*- coding: utf-8 -*-
"""批量巡检所有页面：抓 console 报错 / JS 异常 / 白屏"""
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'

ROUTES = [
    ('/home', '首页'),
    ('/items', '失物招领'),
    ('/items/211', '物品详情'),
    ('/items/publish', '发布招领'),
    ('/notices', '寻物启事'),
    ('/notices/100', '启事详情'),
    ('/claims', '认领管理'),
    ('/feedback', '反馈中心'),
    ('/messages', '消息中心'),
    ('/admin', '管理工作台'),
    ('/point-admin', '点位工作台'),
    ('/archive', '留档区'),
    ('/profile', '个人中心'),
    ('/certificates', '诚信证书'),
]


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
            errors.append('console.error: ' + ' | '.join(
                str(a.get('value', a.get('description', ''))) for a in msg['params'].get('args', []))[:200])
        if msg.get('method') == 'Runtime.exceptionThrown':
            d = msg['params']['exceptionDetails']
            errors.append('exception: ' + str(d.get('exception', {}).get('description', d.get('text')))[:200])


def ev(e, aw=False):
    r = send('Runtime.evaluate', {'expression': e, 'returnByValue': True, 'awaitPromise': aw})
    return r.get('result', {}).get('value')


send('Runtime.enable', {})
send('Page.enable', {})
send('Network.enable', {})
send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})

d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.2)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

for path, name in ROUTES:
    errors.clear()
    send('Page.navigate', {'url': 'http://localhost' + path})
    time.sleep(3.2)
    real = ev('location.pathname')
    nodes = ev("document.querySelector('#app') ? document.querySelector('#app').children.length : 0")
    txtlen = ev("(document.body.innerText || '').length")
    status = 'OK' if real == path and nodes >= 1 and txtlen > 60 else 'BAD'
    print('%-8s %-12s -> %-12s 节点=%-2s 字数=%-5s %s' % (status, name, real, nodes, txtlen,
          ('| ' + ' ; '.join(set(errors))[:260]) if errors else ''), flush=True)
