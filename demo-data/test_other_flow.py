# -*- coding: utf-8 -*-
"""实测三：其他纠纷 EXECUTE 按处置单四项回滚（含附加处罚文案）"""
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
    r = subprocess.run(['docker', 'exec', 'school-mysql', 'mysql', '-uroot', '-proot123456', '-N', '-e',
                        'USE school_lost_found; ' + q], capture_output=True, text=True, encoding='utf-8')
    return r.stdout.strip()


max_credit = int(sql('SELECT COALESCE(MAX(id),0) FROM credit_log;') or 0)
max_msg = int(sql('SELECT COALESCE(MAX(id),0) FROM sys_message;') or 0)
print('baseline max_credit=%s max_msg=%s' % (max_credit, max_msg))

sql("DELETE FROM dispute WHERE id=900;")
ins = sql("INSERT INTO dispute (id, applicant_id, apply_id, item_id, dispute_type, description, status, created_at) "
          "VALUES (900, 4, 5, 13, 'OTHER', 'E2E other-type test', 0, NOW());")
new_id = 900
print('created dispute id=%s' % new_id)

d = call('/disputes/%d' % new_id, token=login('admin'))['data']
print('before: status=%s type=%s' % (d['status'], d['disputeType']))

t2 = login('pointadmin2')
ta = login('admin')

r1 = call('/disputes/%d/point-check' % new_id, 'PUT', {
    'note': '现场核对：实物与登记信息不一致，且原物品疑似被他人调换，已联系双方并留存照片，建议整单作废。',
    'verdict': 'OTHER_TRUE'
}, t2)
print('point-check ->', json.dumps(r1, ensure_ascii=False)[:160])

d = call('/disputes/%d' % new_id, token=ta)['data']
print('after site: status=%s dispose=%s suggest=%s' % (d['status'], d.get('siteDispose'), d.get('siteSuggestItems')))

msgs = sql('SELECT id,title FROM sys_message WHERE id>%d ORDER BY id;' % max_msg)
print('order message ->', msgs.replace('\n', ' | '))

r2 = call('/disputes/%d/credit-apply' % new_id, 'PUT', {
    'action': 'EXECUTE',
    'note': '认可站点结论，按处置单四项回滚并作废物品。'
}, ta)
print('credit-apply ->', json.dumps(r2, ensure_ascii=False)[:160])

d = call('/disputes/%d' % new_id, token=ta)['data']
print('final: status=%s actual=%s dispose=%s' % (d['status'], d.get('creditActualItems'), d.get('siteDispose')))

print('item13 status ->', sql('SELECT item_status FROM found_item WHERE id=13;'))
print('new credit rows ->')
print(sql('SELECT id,user_id,change_amount,operation_type,related_apply_id FROM credit_log WHERE id>%d ORDER BY id;' % max_credit))
print('new messages ->', sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg))

# 复原
sql('DELETE FROM dispute WHERE id=%d;' % new_id)
sql('DELETE FROM credit_log WHERE id>%d;' % max_credit)
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
sql('UPDATE found_item SET item_status=3 WHERE id=13;')
sql('UPDATE claim_apply SET credit_rollback=0 WHERE id=5;')
print('restored: dispute=%s item13=%s credit_left=%s msg_left=%s' % (
    sql('SELECT COUNT(*) FROM dispute WHERE id=%d;' % new_id),
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT COUNT(*) FROM credit_log WHERE id>%d;' % max_credit),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
