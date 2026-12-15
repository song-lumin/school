# -*- coding: utf-8 -*-
"""截图：/notices 只显示进行中；/feedback 被下架页含修改重提"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

TAB_TAKEDOWN = '\u88ab\u4e0b\u67b6\u7533\u8bc9'  # 被下架申诉

JS_CARDS = "(() => [...document.querySelectorAll('.notice-card')].map(r => r.innerText.split(String.fromCharCode(10)).join(' | ')).join(' ;; '))()"
JS_TOTAL = "(() => { const t = document.querySelector('.el-pagination__total'); return t ? t.innerText : 'no-total'; })()"
JS_TAB = "(() => { const t = [...document.querySelectorAll('.el-tabs__item')].find(x => x.textContent.indexOf('%s') >= 0); if (t) { t.click(); return 'ok'; } return 'no-tab:' + [...document.querySelectorAll('.el-tabs__item')].map(x => x.textContent.trim()).join('/'); })()" % TAB_TAKEDOWN
JS_TROWS = "(() => [...document.querySelectorAll('.el-table__row')].filter(r => r.offsetParent).map(r => r.innerText.split(String.fromCharCode(10)).join(' | ')).join(' ;; '))()"
JS_EDIT = "(() => { const rows = [...document.querySelectorAll('.el-table__row')].filter(r => r.offsetParent); const row = rows[0]; if (!row) return 'no-row'; const b = [...row.querySelectorAll('button')].find(x => x.textContent.indexOf('\u4fee\u6539\u91cd\u63d0') >= 0); if (!b) return 'no-btn'; b.click(); return 'ok'; })()"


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


def send(m, p=None):
    i[0] += 1
    ws.send(json.dumps({'id': i[0], 'method': m, 'params': p or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get('id') == i[0]:
            return msg.get('result', {})


def ev(e):
    return send('Runtime.evaluate', {'expression': e, 'returnByValue': True}).get('result', {}).get('value')


def shot(name):
    r = send('Page.captureScreenshot', {'format': 'png'})
    open(OUT + '\\' + name, 'wb').write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 2, 'mobile': False})
d = login('user7')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))

send('Page.navigate', {'url': 'http://localhost/notices'})
time.sleep(6)
print('cards=', ev(JS_CARDS), flush=True)
print('total=', ev(JS_TOTAL), flush=True)
shot('demo_notices_public.png')

send('Page.navigate', {'url': 'http://localhost/feedback'})
time.sleep(5.5)
print('tab=', ev(JS_TAB), flush=True)
time.sleep(2.5)
print('trows=', ev(JS_TROWS), flush=True)
shot('demo_takedown_list.png')
print('edit=', ev(JS_EDIT), flush=True)
time.sleep(1.8)
shot('demo_takedown_edit.png')
