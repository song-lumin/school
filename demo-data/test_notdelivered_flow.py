# -*- coding: utf-8 -*-
"""实测七：从未实际投放 —— 只退投放 1 分，不动 3 分与转发分（工单 5 / item20）"""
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
print('item20=%s apply8(status,reason)=%s' % (
    sql('SELECT item_status FROM found_item WHERE id=20;'),
    sql('SELECT CONCAT(apply_status,"|",reject_reason) FROM claim_apply WHERE id=8;')))

t1 = login('pointadmin1')
ta = login('admin')

r1 = call('/disputes/5/point-check', 'PUT', {
    'note': '调取货架与入库记录：该点位从未收到这台手机，发布人也没有交物登记，确认从未实际投放。',
    'verdict': 'NF_NOT_DELIVERED'
}, t1)
print('site ->', json.dumps(r1, ensure_ascii=False)[:100])

d = call('/disputes/5', token=ta)['data']
print('after site: status=%s dispose=%s suggest=%s' % (d['status'], d.get('siteDispose'), d.get('siteSuggestItems')))

r2 = call('/disputes/5/credit-apply', 'PUT', {'action': 'EXECUTE', 'note': '认可站点结论：虚假招领，退投放 1 分并扣 2 分。'}, ta)
print('credit ->', json.dumps(r2, ensure_ascii=False)[:120])

d = call('/disputes/5', token=ta)['data']
print('final: status=%s actual=%s' % (d['status'], d.get('creditActualItems')))
print('item20 after ->', sql('SELECT item_status FROM found_item WHERE id=20;'))
print('apply8 after ->', sql('SELECT CONCAT(apply_status,"|",reject_reason) FROM claim_apply WHERE id=8;'))
print('new credit ->')
print(sql('SELECT id,user_id,change_amount,operation_type FROM credit_log WHERE id>%d ORDER BY id;' % max_credit))

# 复原：工单 5 回未处理、清场站字段；item20 回认领中；apply8 回原驳回原因
sql("UPDATE dispute SET status=0, site_verdict=NULL, site_dispose=NULL, site_suggest_items=NULL, "
    "need_review=0, site_resolved_at=NULL, point_check_note=NULL, point_checker_id=NULL, point_checked_at=NULL, "
    "credit_actual_items=NULL, credit_handler_id=NULL, credit_handled_at=NULL, handler_note=NULL, handle_result=NULL, "
    "handler_id=NULL, handled_at=NULL WHERE id=5;")
sql('UPDATE found_item SET item_status=2 WHERE id=20;')
sql("UPDATE claim_apply SET apply_status=2, reject_reason='站点核查：投放点无该实物，招领已作废' WHERE id=8;")
sql('DELETE FROM credit_log WHERE id>%d;' % max_credit)
sql('DELETE FROM sys_message WHERE id>%d;' % max_msg)
print('restored: dispute5=%s item20=%s apply8=%s credit=%s msg=%s' % (
    sql('SELECT CONCAT(status,"|",IFNULL(site_verdict,"NULL")) FROM dispute WHERE id=5;'),
    sql('SELECT item_status FROM found_item WHERE id=20;'),
    sql('SELECT CONCAT(apply_status,"|",reject_reason) FROM claim_apply WHERE id=8;'),
    sql('SELECT COUNT(*) FROM credit_log WHERE id>%d;' % max_credit),
    sql('SELECT COUNT(*) FROM sys_message WHERE id>%d;' % max_msg)))
