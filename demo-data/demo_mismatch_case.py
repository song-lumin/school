# -*- coding: utf-8 -*-
"""在系统里造一条「误领 → 放回」的演示案例，停在待归还(7)，供页面演示"""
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
    return (r.stdout or '').strip()


t_user2 = login('user9')       # 林可 · 拾获人（user2 本周招领额度已满）
t_user1 = login('user1')       # 张明 · 认领人
t_pa1 = login('pointadmin1')   # 周敏 · 图书馆点
t_admin = login('admin')

print('--- 1. 发布招领 ---')
pub = call('/found-items', 'POST', {
    'title': '罗技 M330 静音无线鼠标（示例）',
    'category': '电子产品',
    'description': '图书馆三楼自习区靠窗座位拾到，灰色，接收器在电池仓里。',
    'foundLocation': '图书馆三楼自习区',
    'dropPointId': 1,
    'foundTime': '2026-11-18T09:15:00',
    'foundTimeText': '昨天上午',
    'foundTimePrecision': 2,
    'claimQuestion': '鼠标底部贴纸是什么颜色？',
    'referenceAnswer': '橙色',
    'perishable': 0
}, t_user2)
print('publish ->', json.dumps(pub, ensure_ascii=False)[:120])
item_id = pub['data']['id'] if isinstance(pub.get('data'), dict) else int(pub['data'])
print('item id =', item_id)

print('--- 2. 送到点位并标记已投放 ---')
print('mark-placed ->', json.dumps(call('/found-items/%d/mark-placed' % item_id, 'PUT', None, t_user2), ensure_ascii=False)[:80])

print('--- 3. 站点巡检核对，发投放分 ---')
print('check ->', json.dumps(call('/drop-points/1/check', 'PUT', {'itemId': item_id, 'checkNote': '实物已在货架，与描述一致'}, t_pa1), ensure_ascii=False)[:90])
print('item status =', sql('SELECT item_status FROM found_item WHERE id=%d;' % item_id))

print('--- 4. 张明申请认领 ---')
apply = call('/claims', 'POST', {'itemId': item_id, 'answer': '橙色'}, t_user1)
print('apply ->', json.dumps(apply, ensure_ascii=False)[:110])
apply_id = apply['data']['id'] if isinstance(apply.get('data'), dict) else int(apply['data'])

print('--- 5. 拾获人审核通过 ---')
print('approve ->', json.dumps(call('/claims/%d/approve' % apply_id, 'PUT', None, t_user2), ensure_ascii=False)[:80])
print('item status =', sql('SELECT item_status FROM found_item WHERE id=%d;' % item_id))

print('--- 6. 张明到站取件 ---')
print('pickup ->', json.dumps(call('/claims/%d/pickup' % apply_id, 'PUT',
                                  {'pickupPhoto': '/uploads/demo-pickup.jpg', 'pickupSignature': '张明'}, t_user1),
                            ensure_ascii=False)[:100])
print('item status =', sql('SELECT item_status FROM found_item WHERE id=%d;' % item_id))

print('--- 7. 张明发现拿错，提「物品不符」 ---')
dis = call('/disputes', 'POST', {
    'disputeType': 'ITEM_MISMATCH',
    'applyId': apply_id,
    'itemId': item_id,
    'description': '回宿舍拆开发现不是我的那只鼠标：我的外壳有划痕、贴纸是蓝色。这只是灰色的，应该是我拿错了别人的。'
}, t_user1)
print('dispute ->', json.dumps(dis, ensure_ascii=False)[:110])
dispute_id = dis['data']['id'] if isinstance(dis.get('data'), dict) else int(dis['data'])

print('--- 8. 站点核验：确认误领 ---')
print('point-check ->', json.dumps(call('/disputes/%d/point-check' % dispute_id, 'PUT', {
    'note': '核对取件照片与货架记录：该件确系他人招领，取件人当场认错，同意送回。责任在认领人拿错，物品完好。',
    'verdict': 'MISMATCH_TRUE'
}, t_pa1), ensure_ascii=False)[:100])
print('after site: status/dispose ->', sql(
    'SELECT CONCAT(status,"|",IFNULL(site_dispose,"NULL"),"|",IFNULL(site_suggest_items,"NULL")) FROM dispute WHERE id=%d;' % dispute_id))

print('--- 9. 系统管理员执行积分回滚 ---')
print('credit-apply ->', json.dumps(call('/disputes/%d/credit-apply' % dispute_id, 'PUT',
                                         {'action': 'EXECUTE', 'note': '按站点结论执行：回滚本次成交的拾获 +3、认领 +1。'},
                                         t_admin), ensure_ascii=False)[:100])

print('--- 结果 ---')
print('item status（应为 7 待归还）:', sql('SELECT item_status FROM found_item WHERE id=%d;' % item_id))
print('apply:', sql('SELECT CONCAT(apply_status,"|",credit_rollback) FROM claim_apply WHERE id=%d;' % apply_id))
print('dispute:', sql('SELECT CONCAT(status,"|",IFNULL(credit_actual_items,"NULL")) FROM dispute WHERE id=%d;' % dispute_id))
print('积分流水:')
print(sql('SELECT id,user_id,change_amount,operation_type FROM credit_log WHERE related_item_id=%d ORDER BY id;' % item_id))
print('用户分：')
print(sql('SELECT id,credit_score FROM user WHERE id IN (4,5);'))
print('IDS = item:%d apply:%d dispute:%d' % (item_id, apply_id, dispute_id))
