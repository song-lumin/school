# -*- coding: utf-8 -*-
"""看看当前开着的标签页加载的是不是最新构建的代码"""
import json
import urllib.request
from websocket import create_connection

CDP = 'http://127.0.0.1:9333'

with urllib.request.urlopen(CDP + '/json/list') as r:
    tabs = json.loads(r.read().decode('utf-8'))

print('打开的标签页:', len(tabs), flush=True)
for t in tabs:
    if t.get('type') != 'page':
        continue
    print('---', t.get('url'), flush=True)
    try:
        ws = create_connection(t['webSocketDebuggerUrl'], timeout=15)
        ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                            'params': {'expression': """(() => {
  const js = [...document.querySelectorAll('script[src]')].map(s => s.src.split('/').pop());
  return { title: document.title, path: location.pathname + location.search, scripts: js,
           appNodes: document.querySelector('#app') ? document.querySelector('#app').children.length : 0 };
})()""", 'returnByValue': True}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get('id') == 1:
                print('   ', json.dumps(msg['result']['result'].get('value') or msg['result'], ensure_ascii=False), flush=True)
                break
        ws.close()
    except Exception as e:
        print('    读取失败:', e, flush=True)

# 服务端当前的入口引用
with urllib.request.urlopen('http://localhost/') as r:
    html = r.read().decode('utf-8')
import re
print('服务端最新入口脚本:', re.findall(r'src="(/assets/[^"]+)"', html), flush=True)
