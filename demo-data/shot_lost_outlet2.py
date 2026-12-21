# -*- coding: utf-8 -*-
"""丢失待查：先切到体育馆站点，再筛「丢失待查」，截两个出口按钮与确认弹窗"""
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


PICK = """(function(label){
  const poppers = [...document.querySelectorAll('.el-popper')].filter(p => p.offsetParent !== null && getComputedStyle(p).visibility !== 'hidden');
  const last = poppers[poppers.length - 1];
  if (!last) return 'no-popper';
  const items = [...last.querySelectorAll('.el-select-dropdown__item')];
  const hit = items.find(e => e.textContent.trim() === label);
  if (!hit) return 'no-hit:' + items.map(e => e.textContent.trim()).join('/');
  hit.click();
  return 'picked ' + label;
})(%s)"""

send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 980, 'deviceScaleFactor': 2, 'mobile': False})
d = login('pointadmin1')
send('Page.navigate', {'url': 'http://localhost/login'})
time.sleep(1.5)
ev("localStorage.setItem('token', %s); localStorage.setItem('user', %s);" % (
    json.dumps(d['token']), json.dumps(json.dumps(d['user'], ensure_ascii=False))))
send('Page.navigate', {'url': 'http://localhost/point-admin'})
time.sleep(4)

# 1) 顶部切站点 -> 体育馆
print(ev("""(() => {
  const s = document.querySelector('.card-header .el-select input');
  if (!s) return 'no-select';
  s.focus(); s.click(); return 'open site-select';
})()"""), flush=True)
time.sleep(1.0)
print(ev(PICK % json.dumps('体育馆失物招领处', ensure_ascii=False)), flush=True)
time.sleep(3.0)
print('site=', ev("document.querySelector('.card-header .el-select input').value"), flush=True)

# 2) 在站清单的「业务状态」筛「丢失待查」
print(ev("""(() => {
  const bars = [...document.querySelectorAll('.filter-bar')].filter(b => b.offsetParent !== null);
  const bar = bars[0];
  const sels = bar.querySelectorAll('.el-select');
  const inp = sels[sels.length - 1].querySelector('input');
  inp.focus(); inp.click(); return 'open biz-select, selects=' + sels.length;
})()"""), flush=True)
time.sleep(1.0)
print(ev(PICK % json.dumps('丢失待查', ensure_ascii=False)), flush=True)
time.sleep(2.2)

print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const rows = [...tables[0].querySelectorAll('tbody tr')].map(tr =>
      [...tr.querySelectorAll('td')].map(td => td.innerText.trim()).filter(Boolean).join(' | '));
  return 'rows=' + rows.length + ' | ' + rows.join(' || ');
})()"""), flush=True)
print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const btns = [...tables[0].querySelectorAll('tbody button')].map(b => b.innerText.trim());
  return 'buttons=' + JSON.stringify(btns);
})()"""), flush=True)
shot('demo_point_lost_list.png')

# 3) 确认丢失弹窗
print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const b = [...tables[0].querySelectorAll('tbody button')].find(x => x.innerText.includes('确认丢失'));
  if (!b) return 'no-btn';
  b.click(); return 'clicked confirm-lost';
})()"""), flush=True)
time.sleep(1.2)
print(ev("""(() => {
  const box = document.querySelector('.el-message-box');
  return box ? box.innerText.replace(/\\n+/g, ' / ') : 'no-box';
})()"""), flush=True)
shot('demo_point_lost_confirm_dialog.png')
print(ev("""(() => {
  const c = [...document.querySelectorAll('.el-message-box__btns button')].find(b => b.innerText.includes('再等等'));
  if (c) { c.click(); return 'canceled'; } return 'no-cancel';
})()"""), flush=True)
time.sleep(1.0)

# 4) 已找回弹窗
print(ev("""(() => {
  const tables = [...document.querySelectorAll('.el-table')].filter(t => t.offsetParent !== null);
  const b = [...tables[0].querySelectorAll('tbody button')].find(x => x.innerText.includes('已找回'));
  if (!b) return 'no-btn';
  b.click(); return 'clicked recovered';
})()"""), flush=True)
time.sleep(1.2)
print(ev("""(() => {
  const box = document.querySelector('.el-message-box');
  return box ? box.innerText.replace(/\\n+/g, ' / ') : 'no-box';
})()"""), flush=True)
shot('demo_point_lost_recover_dialog.png')
print(ev("""(() => {
  const c = [...document.querySelectorAll('.el-message-box__btns button')].find(b => b.innerText.includes('再确认一下'));
  if (c) { c.click(); return 'canceled'; } return 'no-cancel';
})()"""), flush=True)
