# -*- coding: utf-8 -*-
"""实测六：冒领全链路 —— 扣 5 分、计误领、四项回滚"""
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
score_before = sql('SELECT CONCAT(credit_score, ",", misclaim_count) FROM user WHERE id=14;')
item_before = sql('SELECT item_status FROM found_item WHERE id=13;')
print('baseline credit=%s msg=%s user14(score,misclaim)=%s item13=%s' % (max_credit, max_msg, score_before, item_before))

sql('DELETE FROM dispute WHERE id=903;')
sql("INSERT INTO dispute (id, applicant_id, apply_id, item_id, dispute_type, description, status, created_at) "
    "VALUES (903, 4, 5, 13, 'FALSE_CLAIM', 'E2E false claim flow', 0, NOW());")

t2 = login('pointadmin2')
ta = login('admin')

r1 = call('/disputes/903/point-check', 'PUT', {
    'note': '核对取件凭证与监控：取件人答不出验证问题、无法出示学生证，监控显示其取走后未登记，确认冒领。',
    'verdict': 'FALSE_CLAIM_TRUE'
}, t2)
print('site ->', json.dumps(r1, ensure_ascii=False)[:100])

d = call('/disputes/903', token=ta)['data']
print('after site: status=%s dispose=%s suggest=%s' % (d['status'], d.get('siteDispose'), d.get('siteSuggestItems')))

r2 = call('/disputes/903/credit-apply', 'PUT', {'action': 'EXECUTE', 'note': '认可站点结论，按冒领规则执行。'}, ta)
print('credit ->', json.dumps(r2, ensure_ascii=False)[:120])

d = call('/disputes/903', token=ta)['data']
print('final: status=%s actual=%s' % (d['status'], d.get('creditActualItems')))
print('user14 after ->', sql('SELECT CONCAT(credit_score, ",", misclaim_count) FROM user WHERE id=14;'))
print('item13 after ->', sql('SELECT item_status FROM found_item WHERE id=13;'))
print('new credit ->')
print(sql('SELECT id,user_id,change_amount,operation_type FROM credit_log WHERE id>%d ORDER BY id;' % max_credit))

# 复原
sql('DELETE FROM dispute WHERE id=903;')
sql('DELETE FROM credit_log WHERE id>%d;' % max_credit)
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
sql('UPDATE user SET credit_score=%s, misclaim_count=%s WHERE id=14;' % tuple(score_before.split(',')))
sql('UPDATE found_item SET item_status=%s WHERE id=13;' % item_before)
sql('UPDATE claim_apply SET credit_rollback=0 WHERE id=5;')
print('restored: dispute=%s user14=%s item13=%s credit=%s msg=%s' % (
    sql('SELECT COUNT(*) FROM dispute WHERE id=903;'),
    sql('SELECT CONCAT(credit_score, ",", misclaim_count) FROM user WHERE id=14;'),
    sql('SELECT item_status FROM found_item WHERE id=13;'),
    sql('SELECT COUNT(*) FROM credit_log WHERE id>%d;' % max_credit),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
