# -*- coding: utf-8 -*-
"""实测四：处置单是否写清附加处罚（只到站点提交，不执行积分）"""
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


max_msg = int(sql('SELECT COALESCE(MAX(id),0) FROM sys_message;') or 0)
sql('DELETE FROM dispute WHERE id=901;')
sql("INSERT INTO dispute (id, applicant_id, apply_id, item_id, dispute_type, description, status, created_at) "
    "VALUES (901, 4, 8, 20, 'FALSE_CLAIM', 'E2E punish text test', 0, NOW());")
print('created dispute 901, max_msg=%s' % max_msg)

t1 = login('pointadmin1')
r = call('/disputes/901/point-check', 'PUT', {
    'note': '核对取件凭证与监控：取件人既说不出验证问题答案，也拿不出学生证，监控显示其冒领后直接离开，确认冒领。',
    'verdict': 'FALSE_CLAIM_TRUE'
}, t1)
print('point-check ->', json.dumps(r, ensure_ascii=False)[:120])

msgs = sql('SELECT CONCAT(id, " :: ", title, " :: ", content) FROM sys_message WHERE id>%d ORDER BY id;' % max_msg)
for line in msgs.split('\n'):
    print(line[:400])

sql('DELETE FROM dispute WHERE id=901;')
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
print('restored: dispute901=%s msg_left=%s' % (
    sql('SELECT COUNT(*) FROM dispute WHERE id=901;'),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
