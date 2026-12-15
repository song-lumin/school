# -*- coding: utf-8 -*-
"""实测九：误领件放回 → 回公开且重新计时"""
import json
import subprocess
import urllib.request

BASE = 'http://localhost/api'


def call(path, method='GET', body=None, token=None):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json;charset=UTF-8')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode('utf-8'))


def login(u):
    return call('/auth/login', 'POST', {'username': u, 'password': '123456'})['data']['token']


def sql(q):
    r = subprocess.run(['docker', 'exec', 'school-mysql', 'mysql', '-uroot', '-proot123456', '-N',
                        '--default-character-set=utf8mb4', '-e',
                        'USE school_lost_found; ' + q], capture_output=True, text=True, encoding='utf-8')
    return (r.stdout or '').strip()


orig = sql('SELECT CONCAT(item_status,"|",published_at,"|",IFNULL(perishable,0)) FROM found_item WHERE id=13;')
max_msg = int(sql('SELECT MAX(id) FROM sys_message;') or 0)
print('item13 原状态:', orig)

# 模拟：物品被误领后放回，站点确认入库（把发布时间设成 20 天前，看是否重新计时）
sql('UPDATE found_item SET item_status=7, published_at=DATE_SUB(NOW(), INTERVAL 20 DAY) WHERE id=13;')
t2 = login('pointadmin2')
r = call('/drop-points/4/return-in/13', 'PUT', None, t2)
print('return-in ->', json.dumps(r, ensure_ascii=False)[:110])
print('入库后:', sql('SELECT CONCAT(item_status,"|",published_at,"|",expire_warning_sent) FROM found_item WHERE id=13;'))
print('发布时间距现在(小时):', sql('SELECT ROUND(TIMESTAMPDIFF(MINUTE,published_at,NOW())/60,1) FROM found_item WHERE id=13;'))

sql("UPDATE found_item SET item_status=%s, published_at='%s' WHERE id=13;" % (
    orig.split('|')[0], orig.split('|')[1]))
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
print('复原:', sql('SELECT CONCAT(item_status,"|",published_at) FROM found_item WHERE id=13;'),
      'msg_extra=', sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg))
