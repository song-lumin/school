# -*- coding: utf-8 -*-
"""
丢失档案 + 取走 +1 归属 端到端验证（自带造数与清理）

覆盖：
  1. 判丢后按需补档（BACKFILL）—— GET /api/lost-records/{itemId} 现场建档案
  2. 补录失主与联系方式（平台通知）—— PUT /api/lost-records/{itemId}
  3. 按档案通知失主 —— POST /api/lost-records/{itemId}/notify（notify_count++ 且真发站内信）
  4. 失主候选搜索 —— GET /api/lost-records/owners?keyword=
  5. 找回（点位标记）→ 档案 recovered_at
  6. 取走登记带取走人 → 认领 +1 结算给真正来拿的人（本轮核心修复）
  7. 重复取走被拦（409）
  8. 联系方式选「暂不联系」时再通知被拦（409）
  9. 越权：别的点位负责人看不到本点位档案（403）
 10. 取走人不是原认领人时，原申请人收到「物品已由他人取走」通知
"""
import subprocess
import sys

import requests

BASE = "http://localhost/api"
MYSQL = ["docker", "exec", "-i", "school-mysql", "mysql", "-uroot", "-proot123456",
         "-N", "-B", "--default-character-set=utf8mb4", "school_lost_found"]

PASS, FAIL = [], []


def sql(q):
    r = subprocess.run(MYSQL + ["-e", q], capture_output=True)
    out = r.stdout.decode("utf-8", "ignore").strip()
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "ignore")
        raise RuntimeError(f"SQL 失败: {q}\n{err}")
    return out


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"  -> {detail}" if detail else ""))


def login(username):
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "123456"}, timeout=15)
    body = r.json()
    token = (body.get("data") or {}).get("token")
    assert token, f"登录失败 {username}: {body}"
    return {"Authorization": f"Bearer {token}"}


def main():
    # ---------- 造数 ----------
    sql("DELETE FROM lost_record WHERE item_id IN (SELECT id FROM found_item WHERE title LIKE 'E2EARCHIVE%');")
    sql("DELETE FROM credit_log WHERE related_item_id IN (SELECT id FROM (SELECT id FROM found_item WHERE title LIKE 'E2EARCHIVE%') t);")
    sql("DELETE FROM sys_message WHERE user_id IN (SELECT id FROM `user` WHERE username LIKE 'e2earchive%');")
    sql("DELETE FROM sys_message WHERE content LIKE '%E2EARCHIVE%';")
    sql("DELETE FROM found_item WHERE title LIKE 'E2EARCHIVE%';")
    sql("DELETE FROM `user` WHERE username LIKE 'e2earchive%';")

    sql("INSERT INTO `user`(username, password, real_name, role, credit_score, status, created_at, updated_at) "
        "VALUES('e2earchive_owner','123456','档案测试失主','USER',100,1,NOW(),NOW());")
    owner_id = int(sql("SELECT id FROM `user` WHERE username='e2earchive_owner';"))
    sql("INSERT INTO `user`(username, password, real_name, role, credit_score, status, created_at, updated_at) "
        "VALUES('e2earchive_other','123456','档案测试他人','USER',100,1,NOW(),NOW());")
    other_id = int(sql("SELECT id FROM `user` WHERE username='e2earchive_other';"))
    sql("INSERT INTO `user`(username, password, real_name, role, credit_score, status, created_at, updated_at) "
        "VALUES('e2earchive_founder','123456','档案测试拾获者','USER',100,1,NOW(),NOW());")
    founder_id = int(sql("SELECT id FROM `user` WHERE username='e2earchive_founder';"))

    # 一件「已判丢」的物品：lost_at 有值、无档案 → 触发 BACKFILL
    sql(f"INSERT INTO found_item(title, category, found_location, found_time, found_time_precision, "
        f"claim_question, perishable, is_valuable, item_status, founder_id, published_at, "
        f"expire_warning_sent, created_at, updated_at, appeal_status, drop_point_id, lost_at) "
        f"VALUES('E2EARCHIVE 银色编织手链','饰品','图书馆一层服务台',NOW(),0,'链扣上刻着什么字？',0,0,8,"
        f"{founder_id},NOW(),0,NOW(),NOW(),0,1,DATE_SUB(NOW(), INTERVAL 1 DAY));")
    item_id = int(sql("SELECT id FROM found_item WHERE title LIKE 'E2EARCHIVE%';"))
    print(f"造数完成：item={item_id} owner={owner_id} other={other_id} founder={founder_id}")

    admin = login("admin")
    p1 = login("pointadmin1")   # 点位 1（图书馆）
    p2 = login("pointadmin2")   # 点位 2/4

    # ---------- 1. 按需补档 ----------
    r = requests.get(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15)
    doc = r.json().get("data") or {}
    check("1 判丢后自动补档", r.status_code == 200 and doc.get("itemId") == item_id and doc.get("lostSource") == "BACKFILL",
          f"status={r.status_code} lostSource={doc.get('lostSource')} lostAt={doc.get('lostAt')}")
    check("1b 档案带处置轨迹", len(doc.get("timeline") or []) >= 1, f"timeline={len(doc.get('timeline') or [])}")

    # ---------- 2. 补录失主 ----------
    r = requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": owner_id, "ownerName": "李同学", "ownerPhone": "13800002345",
        "ownerNote": "失主自述 12/16 下午在图书馆自习时遗失"
    })
    doc = r.json().get("data") or {}
    check("2 补录失主 + 电话（渠道自动 PLATFORM）",
          r.status_code == 200 and doc.get("ownerUserId") == owner_id
          and doc.get("ownerPhone") == "13800002345" and doc.get("contactChannel") == "PLATFORM",
          f"owner={doc.get('ownerName')} phone={doc.get('ownerPhone')} channel={doc.get('contactChannel')}")

    # ---------- 2b. 只有电话没有账号 → 自动 OFFLINE；非法电话被拒 ----------
    r = requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": 0, "ownerName": "李同学", "ownerPhone": "020-88886666"
    })
    doc = r.json().get("data") or {}
    check("2b 只有电话 → OFFLINE 且清空账号",
          r.status_code == 200 and doc.get("ownerUserId") is None
          and doc.get("ownerPhone") == "020-88886666" and doc.get("contactChannel") == "OFFLINE",
          f"userId={doc.get('ownerUserId')} phone={doc.get('ownerPhone')} channel={doc.get('contactChannel')}")
    r = requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": 0, "ownerName": "李同学", "ownerPhone": "123"
    })
    check("2c 电话格式非法被拒", r.status_code == 400, f"http={r.status_code}")
    # 回到带账号的档案，继续后面的用例
    requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": owner_id, "ownerName": "李同学", "ownerPhone": "13800002345"
    })

    # ---------- 3. 通知失主 ----------
    r = requests.post(f"{BASE}/lost-records/{item_id}/notify", headers=admin, timeout=20)
    doc = r.json().get("data") or {}
    msg_n = int(sql(f"SELECT COUNT(*) FROM sys_message WHERE user_id={owner_id} AND biz_type='LOST_RECORD';"))
    check("3 按档案通知失主", r.status_code == 200 and doc.get("notifyCount") == 1 and msg_n >= 1,
          f"notifyCount={doc.get('notifyCount')} 站内信={msg_n}")

    # ---------- 4. 失主候选搜索 ----------
    r = requests.get(f"{BASE}/lost-records/owners", headers=admin, params={"keyword": "e2earchive_owner"}, timeout=15)
    rows = r.json().get("data") or []
    check("4 失主候选搜索", r.status_code == 200 and any(x.get("id") == owner_id for x in rows), f"命中 {len(rows)} 条")

    # ---------- 9. 越权（先测，避免后面状态变化影响） ----------
    r = requests.get(f"{BASE}/lost-records/{item_id}", headers=p2, timeout=15)
    body = r.json()
    check("9 别的点位看不到档案", r.status_code == 403 or body.get("code") == 403,
          f"http={r.status_code} code={body.get('code')}")

    # ---------- 8. 联系方式=暂不联系时再通知应被拦 ----------
    requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": owner_id, "ownerName": "李同学", "ownerPhone": "", "contactChannel": "NONE", "ownerNote": ""
    })
    r = requests.post(f"{BASE}/lost-records/{item_id}/notify", headers=admin, timeout=15)
    body = r.json()
    check("8 暂不联系时通知被拦", body.get("code") == 409, f"code={body.get('code')} msg={body.get('message')}")
    # 恢复成平台通知
    requests.put(f"{BASE}/lost-records/{item_id}", headers=admin, timeout=15, json={
        "ownerUserId": owner_id, "ownerName": "李同学", "ownerPhone": "13800002345", "contactChannel": "PLATFORM", "ownerNote": ""
    })

    # ---------- 5. 找回 ----------
    r = requests.put(f"{BASE}/drop-points/lost/{item_id}/lost-recovered", headers=p1, timeout=15)
    if r.status_code == 404:  # 兼容真实路由
        r = requests.put(f"{BASE}/drop-points/1/items/{item_id}/lost-recovered", headers=p1, timeout=15)
    doc = (requests.get(f"{BASE}/lost-records/{item_id}", headers=p1, timeout=15).json().get("data") or {})
    check("5 找回写入档案", r.status_code == 200 and doc.get("recoveredAt"),
          f"http={r.status_code} recoveredAt={doc.get('recoveredAt')}")

    # ---------- 6. 取走登记（取走人 = 原失主，走平台账号） ----------
    r = requests.put(f"{BASE}/drop-points/lost/{item_id}/taken", headers=p1, timeout=20, json={
        "takerUserId": owner_id, "takerName": "李同学", "handoverNote": "本人凭学生证领取，已当场确认物品完好"
    })
    body = r.json()
    doc = body.get("data") if isinstance(body.get("data"), dict) else {}
    rec = requests.get(f"{BASE}/lost-records/{item_id}", headers=p1, timeout=15).json().get("data") or {}
    claim_credit = int(sql(f"SELECT IFNULL(SUM(change_amount),0) FROM credit_log WHERE related_item_id={item_id} "
                           f"AND user_id={owner_id} AND operation_type='PICKUP_ISSUE' AND change_amount=1;"))
    check("6 取走登记成功", r.status_code == 200, f"http={r.status_code} msg={body.get('message')}")
    check("6b 档案记取走人与结案", rec.get("takenAt") and rec.get("takerName") == "李同学" and rec.get("closeType") == "TAKEN",
          f"taker={rec.get('takerName')} close={rec.get('closeType')}")
    check("6c 认领 +1 发给实际取走人", claim_credit == 1, f"CLAIMANT 合计={claim_credit}")

    # ---------- 7. 重复取走被拦 ----------
    r = requests.put(f"{BASE}/drop-points/lost/{item_id}/taken", headers=p1, timeout=15, json={"takerName": "李同学"})
    check("7 重复取走被拦", r.json().get("code") == 409, f"code={r.json().get('code')}")

    # ---------- 10. 取走人 ≠ 原认领人时的归属 ----------
    # 造第二件丢件，带一条「被物品丢失终止」的申请给 other，再由 owner 现场取走
    sql(f"INSERT INTO found_item(title, category, found_location, found_time, found_time_precision, "
        f"claim_question, perishable, is_valuable, item_status, founder_id, published_at, "
        f"expire_warning_sent, created_at, updated_at, appeal_status, drop_point_id, lost_at) "
        f"VALUES('E2EARCHIVE 黑色雨伞','生活用品','图书馆一层服务台',NOW(),0,'伞柄颜色？',0,0,8,"
        f"{founder_id},NOW(),0,NOW(),NOW(),0,1,DATE_SUB(NOW(), INTERVAL 1 DAY));")
    item2 = int(sql("SELECT id FROM found_item WHERE title LIKE '%黑色雨伞%';"))
    sql(f"INSERT INTO claim_apply(item_id, claimer_id, answer, apply_status, reject_reason, created_at, updated_at) "
        f"VALUES({item2},{other_id},'黑色',2,'物品丢失，本单终止',NOW(),NOW());")
    apply2 = int(sql(f"SELECT id FROM claim_apply WHERE item_id={item2} ORDER BY id DESC LIMIT 1;"))

    requests.get(f"{BASE}/lost-records/{item2}", headers=p1, timeout=15)
    rr = requests.put(f"{BASE}/drop-points/1/items/{item2}/lost-recovered", headers=p1, timeout=15)
    print("     找回响应：" + rr.text[:120])
    r = requests.put(f"{BASE}/drop-points/lost/{item2}/taken", headers=p1, timeout=20, json={
        "takerUserId": owner_id, "takerName": "李同学（本人）", "handoverNote": "原认领人未到，失主本人来取"
    })
    owner_credit = int(sql(f"SELECT IFNULL(SUM(change_amount),0) FROM credit_log WHERE related_item_id={item2} "
                           f"AND user_id={owner_id} AND operation_type='PICKUP_ISSUE' AND change_amount=1;"))
    other_credit = int(sql(f"SELECT IFNULL(SUM(change_amount),0) FROM credit_log WHERE related_item_id={item2} "
                           f"AND user_id={other_id} AND operation_type='PICKUP_ISSUE' AND change_amount=1;"))
    other_msg = int(sql(f"SELECT COUNT(*) FROM sys_message WHERE user_id={other_id} AND title LIKE '%他人取走%';"))
    check("10 取走人≠原认领人：+1 发给实际取走人",
          r.json().get("code") == 200 and owner_credit == 1 and other_credit == 0,
          f"code={r.json().get('code')} item2={item2} owner={owner_credit} other={other_credit}")
    check("10b 原申请人收到「已由他人取走」通知", other_msg >= 1, f"站内信={other_msg}")

    # ---------- 清理 ----------
    ids = f"{item_id},{item2}"
    sql(f"DELETE FROM lost_record WHERE item_id IN ({ids});")
    sql(f"DELETE FROM credit_log WHERE related_item_id IN ({ids});")
    sql(f"DELETE FROM claim_apply WHERE item_id IN ({ids});")
    sql(f"DELETE FROM sys_message WHERE content LIKE '%E2EARCHIVE%' OR content LIKE '%银色编织手链%' OR content LIKE '%黑色雨伞%';")
    sql(f"DELETE FROM found_item WHERE id IN ({ids});")
    sql(f"DELETE FROM `user` WHERE id IN ({owner_id},{other_id},{founder_id});")
    print("测试数据已清理")

    print(f"\n结果：{len(PASS)} PASS / {len(FAIL)} FAIL")
    if FAIL:
        for f in FAIL:
            print("  未通过：" + f)
        sys.exit(1)


if __name__ == "__main__":
    main()