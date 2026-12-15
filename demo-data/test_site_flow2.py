# -*- coding: utf-8 -*-
"""实测二：ADJUST 逐条调整 + REJECT 打回"""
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


t2 = login('pointadmin2')
t1 = login('pointadmin1')
ta = login('admin')

print('== 工单3（物品不符 / 点位4）站点给结论 MISMATCH_TRUE')
print('  ->', json.dumps(call('/disputes/3/point-check', 'PUT', {
    'note': '核对货架与监控：该显卡属另一名同学，认领人拿错，实物仍在认领人家中，已电话联系同意送回。',
    'verdict': 'MISMATCH_TRUE'
}, t2), ensure_ascii=False))

print('== 系统逐条调整（只回滚认领方+招领方认领分，不动物品登记）')
print('  ->', json.dumps(call('/disputes/3/credit-apply', 'PUT', {
    'action': 'ADJUST',
    'rollbackItems': ['CLAIMER', 'PUBLISH_PICKUP'],
    'itemDispose': 'RETURNING',
    'note': '站点已确认误领，撤回认领方 +1 与招领方认领分 +3，转发分保留（转发属实）；物品转待归还，站点收回后重新公开。'
}, ta), ensure_ascii=False))

d3 = call('/disputes/3', token=ta)['data']
print('  工单3 status=%s verdict=%s actual=%s dispose=%s' % (
    d3['status'], d3.get('siteVerdict'), d3.get('creditActualItems'), d3.get('siteDispose')))

print('== 工单5（找不到物品）站点给结论 NF_STOLEN')
print('  ->', json.dumps(call('/disputes/5/point-check', 'PUT', {
    'note': '调取点位监控 15:02-15:10，看到一名男生在无人值守时取走该手机，未登记；物品已不在站。',
    'verdict': 'NF_STOLEN'
}, t1), ensure_ascii=False))

print('== 系统打回（认为监控时段与认领时间不符，要求补证据）')
print('  ->', json.dumps(call('/disputes/5/credit-apply', 'PUT', {
    'action': 'REJECT',
    'note': '监控时段与申诉人取件时间不符，请补充取件时间段的画面或站点登记记录后重新提交。'
}, ta), ensure_ascii=False))

d5 = call('/disputes/5', token=ta)['data']
print('  工单5 status=%s（3=处理中）handlerNote=%s' % (d5['status'], d5.get('handlerNote')))

print('== 重复提交防护：工单3 已结案后再提交')
print('  ->', json.dumps(call('/disputes/3/point-check', 'PUT', {
    'note': '再次提交测试', 'verdict': 'MISMATCH_TRUE'
}, t2), ensure_ascii=False))
