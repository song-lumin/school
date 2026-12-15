# -*- coding: utf-8 -*-
"""实测五：损坏件全链路 —— 结论 VOIDED，收回时绝不再公开"""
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


max_credit = int(sql('SELECT COALESCE(MAX(id),0) FROM credit_log;') or 0)
max_msg = int(sql('SELECT COALESCE(MAX(id),0) FROM sys_message;') or 0)
print('baseline credit=%s msg=%s' % (max_credit, max_msg))

sql('DELETE FROM dispute WHERE id=902;')
sql("INSERT INTO dispute (id, applicant_id, apply_id, item_id, dispute_type, description, status, created_at) "
    "VALUES (902, 4, 5, 13, 'ITEM_DAMAGED', 'E2E damaged flow', 0, NOW());")

t2 = login('pointadmin2')
ta = login('admin')

r1 = call('/disputes/902/point-check', 'PUT', {
    'note': '现场核对：包装盒与卡体均有明显压痕，交付凭证照片显示取件时已存在划痕，属取件后搬运不当。',
    'verdict': 'DAMAGE_CLAIMER'
}, t2)
print('site verdict ->', json.dumps(r1, ensure_ascii=False)[:120])

d = call('/disputes/902', token=ta)['data']
print('after site: status=%s dispose=%s suggest=%s review=%s' % (
    d['status'], d.get('siteDispose'), d.get('siteSuggestItems'), d.get('needReview')))

r2 = call('/disputes/902/credit-apply', 'PUT', {'action': 'EXECUTE', 'note': '认可站点结论，按损坏规则执行。'}, ta)
print('credit ->', json.dumps(r2, ensure_ascii=False)[:140])

d = call('/disputes/902', token=ta)['data']
print('final: status=%s actual=%s dispose=%s' % (d['status'], d.get('creditActualItems'), d.get('siteDispose')))
print('item13 status after settle ->', sql('SELECT item_status FROM found_item WHERE id=13;'))

r3 = call('/drop-points/4/items/13/return-in', 'PUT', {}, ta)
print('return-in ->', json.dumps(r3, ensure_ascii=False)[:160])
print('item13 status after return-in ->', sql('SELECT item_status FROM found_item WHERE id=13;'))

print('new credit ->')
print(sql('SELECT id,user_id,change_amount,operation_type FROM credit_log WHERE id>%d ORDER BY id;' % max_credit))

# 复原
sql('DELETE FROM dispute WHERE id=902;')
sql('DELETE FROM credit_log WHERE id>%d;' % max_credit)
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
sql('UPDATE found_item SET item_status=3 WHERE id=13;')
sql('UPDATE claim_apply SET credit_rollback=0 WHERE id=5;')
print('restored: dispute=%s item13=%s credit=%s msg=%s' % (
    sql('SELECT COUNT(*) FROM dispute WHERE id=902;'),
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT COUNT(*) FROM credit_log WHERE id>%d;' % max_credit),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
