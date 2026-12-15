# -*- coding: utf-8 -*-
"""截图：丢失工单的积分处置弹窗（写明领取分未发放、无需回滚）"""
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
     {'width': 1360, 'height': 780, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.0)
ev("localStorage.clear();localStorage.setItem('token',%s);localStorage.setItem('user',%s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
# 工单 #5 是丢失类、待积分处置，onMounted 会直接打开它的处置弹窗
send('Page.navigate', {'url': 'http://localhost/admin?tab=disputes&dispute=5'})
time.sleep(5.0)
print('弹窗:', ev("!!document.querySelector('.el-dialog') && document.querySelector('.el-dialog').offsetParent !== null"), flush=True)
print('回滚行:', ev("""(() => { const dlg=document.querySelector('.el-dialog'); if(!dlg) return 'none';
  const m=dlg.innerText.match(/站点建议回滚[\\s\\S]{0,80}/); return m?m[0].replace(/\\n/g,' | '):'no-line'; })()"""), flush=True)
print('说明:', ev("""(() => { const t=document.querySelector('.el-dialog textarea'); return t? t.value : 'none'; })()"""), flush=True)
r = send('Page.captureScreenshot', {'format': 'png'})
open(OUT + r'\demo_lost_credit_dialog.png', 'wb').write(base64.b64decode(r['data']))
print('saved', flush=True)
ws.close()
try:
    urllib.request.urlopen(urllib.request.Request(CDP + '/json/close/' + MY, method='PUT'), timeout=8).read()
except Exception:
    pass
