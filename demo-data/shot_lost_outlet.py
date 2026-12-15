# -*- coding: utf-8 -*-
"""丢失待查：站点在站清单的两个出口按钮 —— 筛选、按钮、确认弹窗截图"""
import base64
import json
import time
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'
API = 'http://localhost/api'
OUT = r'D:\codex\codex-data\schoollose\demo-data\shots'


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
    with open(OUT + '\\' + name, 'wb') as f:
        f.write(base64.b64decode(r['data']))
    print('saved', name, flush=True)


send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4)

# 打开「业务状态」下拉（filter-bar 里第二个 el-select）
print('selects=', ev("document.querySelectorAll('.filter-bar .el-select').length"), flush=True)
print(ev("""(() => {
  const sels = document.querySelectorAll('.filter-bar .el-select');
  const s = sels[1];
  const inp = s.querySelector('input');
  inp.focus(); inp.click();
  return 'open ' + inp.placeholder;
})()"""), flush=True)
time.sleep(1.0)

print(ev("""(() => {
  const items = [...document.querySelectorAll('.el-select-dropdown__item')];
  const hit = items.find(e => e.textContent.trim() === '丢失待查');
  if (!hit) { hit.click(); }
  return 'options=' + items.map(e => e.textContent.trim()).join('/') + ' hit=' + (hit ? 'yes' : 'no');
})()"""), flush=True)
time.sleep(1.5)

# 若下拉没开成功，兜底用关键字搜索（元素缺失会抛错，脚本继续）
print(ev("""(() => {
  const rows = [...document.querySelectorAll('.el-table__body tbody tr')].map(tr =>
     [...tr.querySelectorAll('td')].map(td => td.innerText.trim()).filter(Boolean).join(' | '));
  return 'rows=' + rows.length + '\\n' + rows.join('\\n');
})()"""), flush=True)

st = ev("""(() => {
  const btns = [...document.querySelectorAll('.el-table__body button')].map(b => b.innerText.trim());
  return 'buttons=' + JSON.stringify(btns);
})()""")
print(st, flush=True)
shot('demo_point_lost_list.png')

# 点第一行的「确认丢失·归档」看确认弹窗
print(ev("""(() => {
  const b = [...document.querySelectorAll('.el-table__body tbody tr button')].find(x => x.innerText.includes('确认丢失'));
  if (!b) return 'no-btn';
  b.click(); return 'clicked-confirm-lost';
})()"""), flush=True)
time.sleep(1.2)
print(ev("""(() => {
  const box = document.querySelector('.el-message-box');
  return box ? box.innerText.replace(/\\n+/g, ' / ') : 'no-box';
})()"""), flush=True)
shot('demo_point_lost_confirm_dialog.png')

# 取消
print(ev("""(() => {
  const cancel = [...document.querySelectorAll('.el-message-box__btns button')].find(b => b.innerText.includes('再等等') || b.innerText.includes('取消'));
  if (cancel) { cancel.click(); return 'canceled'; }
  return 'no-cancel';
})()"""), flush=True)
time.sleep(0.8)

# 点「已找回·重新公开」看确认弹窗
print(ev("""(() => {
  const b = [...document.querySelectorAll('.el-table__body tbody tr button')].find(x => x.innerText.includes('已找回'));
  if (!b) return 'no-btn';
  b.click(); return 'clicked-recovered';
})()"""), flush=True)
time.sleep(1.2)
print(ev("""(() => {
  const box = document.querySelector('.el-message-box');
  return box ? box.innerText.replace(/\\n+/g, ' / ') : 'no-box';
})()"""), flush=True)
shot('demo_point_lost_recover_dialog.png')
print(ev("""(() => {
  const cancel = [...document.querySelectorAll('.el-message-box__btns button')].find(b => b.innerText.includes('再确认一下') || b.innerText.includes('取消'));
  if (cancel) { cancel.click(); return 'canceled'; }
  return 'no-cancel';
})()"""), flush=True)
