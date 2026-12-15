# -*- coding: utf-8 -*-
"""复核：现场取消时被作废的排队人是否真的收到站内信"""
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
    return (r.stdout or '').strip() + ((' ERR:' + r.stderr.strip()) if r.stderr and 'Warning' not in r.stderr else '')


max_msg = int(sql('SELECT MAX(id) FROM sys_message;') or 0)
sql("INSERT INTO claim_apply (item_id,claimer_id,answer,apply_status,reject_count,created_at,updated_at) "
    "VALUES (100,5,'排队申请测试',3,0,NOW(),NOW());")
locked_id = int(sql('SELECT MAX(id) FROM claim_apply;') or 0)

t1 = login('user1')
print('cancel ->', json.dumps(call('/claims/100/cancel-pickup', 'PUT', None, t1), ensure_ascii=False)[:80])
print('item100 ->', sql('SELECT item_status FROM found_item WHERE id=100;'))
print('locked ->', sql('SELECT apply_status FROM claim_apply WHERE id=%d;' % locked_id))
print('消息 ->', sql('SELECT id,user_id,title FROM sys_message WHERE id>%d;' % max_msg))

sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
sql('DELETE FROM claim_apply WHERE id=%d;' % locked_id)
sql('UPDATE found_item SET item_status=2 WHERE id=100;')
sql('UPDATE claim_apply SET apply_status=4, reject_reason=NULL WHERE id=100;')
print('restored item100=%s apply100=%s msg=%s' % (
    sql('SELECT item_status FROM found_item WHERE id=100;'),
    sql('SELECT apply_status FROM claim_apply WHERE id=100;'),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
