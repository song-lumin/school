# -*- coding: utf-8 -*-
"""实测八：损坏案保持「已领取」不吃回；现场取消把排队单作废并逐条通知"""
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
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return {'httpStatus': e.code, 'raw': e.read().decode('utf-8', 'replace')}


def login(u):
    return call('/auth/login', 'POST', {'username': u, 'password': '123456'})['data']['token']


def sql(q):
    r = subprocess.run(['docker', 'exec', 'school-mysql', 'mysql', '-uroot', '-proot123456', '-N',
                        '--default-character-set=utf8mb4', '-e',
                        'USE school_lost_found; ' + q], capture_output=True, text=True, encoding='utf-8')
    return r.stdout.strip()


max_credit = int(sql('SELECT MAX(id) FROM credit_log;') or 0)
max_msg = int(sql('SELECT MAX(id) FROM sys_message;') or 0)
new_did = int(sql('SELECT MAX(id)+1 FROM dispute;') or 0)
print('baseline credit=%s msg=%s new dispute=%s' % (max_credit, max_msg, new_did))
print('item13=%s item100=%s apply100=%s' % (
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT item_status FROM found_item WHERE id=100;'),
    sql('SELECT CONCAT(apply_status,"|",claimer_id) FROM claim_apply WHERE id=100;')))

print('\n===== A. 损坏案：定责后物品保持已领取 =====')
sql("INSERT INTO dispute (id,applicant_id,apply_id,item_id,dispute_type,description,status,created_at,updated_at) "
    "VALUES (%d,14,5,13,'ITEM_DAMAGED','取件后发现杯子有裂痕，怀疑交付前就已损坏',0,NOW(),NOW());" % new_did)

t2 = login('pointadmin2')
r1 = call('/disputes/%d/point-check' % new_did, 'PUT', {
    'note': '调监控核对：交付前无破损，认领人取走时磕碰导致，认领人担责。',
    'verdict': 'DAMAGE_CLAIMER'
}, t2)
print('site ->', json.dumps(r1, ensure_ascii=False)[:90])

ta = login('admin')
d = call('/disputes/%d' % new_did, token=ta)['data']
print('after site: status=%s dispose=%s suggest=%s' % (d['status'], d.get('siteDispose'), d.get('siteSuggestItems')))

r2 = call('/disputes/%d/credit-apply' % new_did, 'PUT', {'action': 'EXECUTE', 'note': '按站点结论执行。'}, ta)
print('credit ->', json.dumps(r2, ensure_ascii=False)[:90])

d = call('/disputes/%d' % new_did, token=ta)['data']
print('final: status=%s actual=%s' % (d['status'], d.get('creditActualItems')))
print('item13 状态 ->', sql('SELECT item_status FROM found_item WHERE id=13;'), '(应为 3 已领取)')
print('新增流水 ->')
print(sql('SELECT id,user_id,change_amount,operation_type FROM credit_log WHERE id>%d ORDER BY id;' % max_credit))

print('\n===== B. 现场取消：排队单作废 + 逐条通知 =====')
sql("INSERT INTO claim_apply (item_id,claimer_id,answer,apply_status,reject_count,created_at,updated_at) "
    "VALUES (100,5,'排队申请测试',3,0,NOW(),NOW());")
locked_id = int(sql('SELECT MAX(id) FROM claim_apply;') or 0)
print('locked apply =', locked_id)

t1 = login('user1')
r3 = call('/claims/100/cancel-pickup', 'PUT', None, t1)
print('cancel ->', json.dumps(r3, ensure_ascii=False)[:90])
print('item100 ->', sql('SELECT item_status FROM found_item WHERE id=100;'), '(应为 1 公开)')
print('apply100 ->', sql('SELECT apply_status FROM claim_apply WHERE id=100;'), '(应为 2 驳回)')
print('locked apply ->', sql('SELECT apply_status FROM claim_apply WHERE id=%d;' % locked_id), '(应为 2 驳回)')
print('user2(5) 收到消息 ->')
print(sql('SELECT id,type,target_id,LEFT(content,60) FROM sys_message WHERE id>%d AND receiver_id=5;' % max_msg))

print('\n===== 复原 =====')
sql('DELETE FROM dispute WHERE id=%d;' % new_did)
sql('DELETE FROM credit_log WHERE id>%d;' % max_credit)
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
sql('DELETE FROM claim_apply WHERE id=%d;' % locked_id)
sql('UPDATE found_item SET item_status=3 WHERE id=13;')
sql('UPDATE found_item SET item_status=2 WHERE id=100;')
sql("UPDATE claim_apply SET apply_status=4, reject_reason=NULL WHERE id=100;")
print('dispute13=%s item13=%s item100=%s apply100=%s credit_extra=%s msg_extra=%s' % (
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT item_status FROM found_item WHERE id=100;'),
    sql('SELECT apply_status FROM claim_apply WHERE id=100;'),
    sql('SELECT COUNT(*) FROM credit_log WHERE id>%d;' % max_credit),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
