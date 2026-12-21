# -*- coding: utf-8 -*-
"""实测：站点结案 → 待积分处置 → 系统执行"""
import json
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


tp = login('pointadmin1')
ta = login('admin')

print('== 点位工单')
lst = call('/disputes/point?page=1&size=20', token=tp)
for r in lst['data']['records']:
    print('  id=%s type=%s status=%s item=%s verdict=%s' % (
        r['id'], r['disputeType'], r['status'], r.get('itemTitle'), r.get('siteVerdict')))

print('== 站点提交结论（102 / NF_FOUND）')
r1 = call('/disputes/102/point-check', 'PUT', {
    'note': '15:20 到 3 宿舍区服务站核对，货架 A 区下方找到该物品，仍在原位，属认领人未看清货架。',
    'verdict': 'NF_FOUND'
}, tp)
print('  ->', json.dumps(r1, ensure_ascii=False))

print('== 系统待处置队列')
q = call('/disputes?status=4&page=1&size=20', token=ta)
for r in q['data']['records']:
    print('  id=%s status=%s verdict=%s text=%s dispose=%s suggest=%s review=%s' % (
        r['id'], r['status'], r.get('siteVerdict'), r.get('siteVerdictText'),
        r.get('siteDispose'), r.get('siteSuggestItems'), r.get('needReview')))

print('== 系统执行积分（EXECUTE）')
r2 = call('/disputes/102/credit-apply', 'PUT', {
    'action': 'EXECUTE',
    'note': '按站点结论：实物在站，不撤回任何积分，物品保持认领中，继续正常取件。'
}, ta)
print('  ->', json.dumps(r2, ensure_ascii=False))

print('== 结案后')
d = call('/disputes/102', token=ta)['data']
print('  status=%s verdict=%s text=%s actual=%s handledAt=%s' % (
    d['status'], d.get('siteVerdict'), d.get('siteVerdictText'), d.get('creditActualItems'), d.get('creditHandledAt')))
print('  handlerNote=', d.get('handlerNote'))
