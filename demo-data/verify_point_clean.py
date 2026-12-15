# -*- generate -*-
import base64, json, time, urllib.request
from websocket import create_connection
CDP='http://127.0.0.1:9333'; API='http://localhost/api'
OUT=r'D:\codex\codex-data\schoollose\demo-data\shots'
def login(u):
    r=urllib.request.Request(API+'/auth/login', data=json.dumps({'username':u,'password':'123456'}).encode(), method='POST')
    r.add_header('Content-Type','application/json;charset=UTF-8')
    return json.loads(urllib.request.urlopen(r).read().decode())['data']
info=json.loads(urllib.request.urlopen(urllib.request.Request(CDP+'/json/new?about:blank',method='PUT')).read().decode())
ws=create_connection(info['webSocketDebuggerUrl'],timeout=40); MY=info['id']; i=[0]
def send(m,p=None):
    i[0]+=1; ws.send(json.dumps({'id':i[0],'method':m,'params':p or {}}))
    while True:
        msg=json.loads(ws.recv())
        if msg.get('id')==i[0]: return msg.get('result',{})
def ev(e,aw=False): return send('Runtime.evaluate',{'expression':e,'returnByValue':True,'awaitPromise':aw}).get('result',{}).get('value')
send('Runtime.enable',{}); send('Page.enable',{})
send('Emulation.setDeviceMetricsOverride',{'width':1360,'height':660,'deviceScaleFactor':2,'mobile':False})
d=login('pointadmin1')
send('Page.navigate',{'url':'http://localhost/login'}); time.sleep(1.0)
ev("localStorage.setItem('token',%s);localStorage.setItem('user',%s);"%(json.dumps(d['token']),json.dumps(json.dumps(d['user'],ensure_ascii=False))))
send('Page.navigate',{'url':'http://localhost/point-admin'}); time.sleep(4.0)
print('含巡检要点:',ev("document.body.innerText.includes('巡检要点')"),flush=True)
print('含等你收尾:',ev("document.body.innerText.includes('等你收尾')"),flush=True)
print('含确认丢失:',ev("document.body.innerText.includes('确认丢失')"),flush=True)
print('内容首屏:',ev("document.querySelector('.stats-note').innerText.trim()"),flush=True)
r=send('Page.captureScreenshot',{'format':'png'})
open(OUT+r'\demo_point_clean.png','wb').write(base64.b64decode(r['data']))
print('saved',flush=True)
ws.close()
try: urllib.request.urlopen(urllib.request.Request(CDP+'/json/close/'+MY,method='PUT'),timeout=8).read()
except Exception: pass
