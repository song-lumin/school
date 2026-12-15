# -*- coding: utf-8 -*-
"""直接读页面卡片的真实数字：逐站切换，抓六张卡片，再与系统仪表盘对比"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'

PICK = """(function(label){
  const poppers = [...document.querySelectorAll('.el-popper')].filter(p => p.offsetParent !== null && getComputedStyle(p).visibility !== 'hidden');
  const last = poppers[poppers.length - 1];
  if (!last) return 'no-popper';
  const items = [...last.querySelectorAll('.el-select-dropdown__item')];
  const hit = items.find(e => e.textContent.trim() === label);
  if (!hit) return 'no-hit:' + items.map(e => e.textContent.trim()).join('/');
  hit.click(); return 'picked ' + label;
})(%s)"""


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


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})
d = login('admin')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4.5)

CARDS = """(() => {
  const cards = [...document.querySelectorAll('.stat-card')].filter(c => c.offsetParent !== null);
  return cards.map(c => {
    const v = c.querySelector('.stat-value');
    const l = c.querySelector('.stat-label');
    const s = c.querySelector('.stat-sub');
    return (l ? l.innerText : '?') + '=' + (v ? v.innerText : '?') + (s ? '(' + s.innerText + ')' : '');
  }).join(' ; ');
})()"""

print('当前站点:', ev("document.querySelector('.card-header .el-select input').value || '(未显示名称)'"), flush=True)
print(ev(CARDS), flush=True)

for name in ['图书馆失物招领处', '学生活动中心站点', '宿舍区服务站', '教学楼管理处', '体育馆失物招领处']:
    ev("""(() => { const s = document.querySelector('.card-header .el-select input'); s.focus(); s.click(); return 1; })()""")
    time.sleep(0.9)
    r = ev(PICK % json.dumps(name, ensure_ascii=False))
    time.sleep(2.6)
    print(name, '->', ev(CARDS), flush=True)
