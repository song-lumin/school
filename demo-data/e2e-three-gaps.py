# -*- coding: utf-8 -*-
"""
三项补缺的端到端验证（自带清理，可重复跑）：
1. 待归还时限兜底：满 14 天催点位一次 / 满 30 天自动作废（用临时物品造数据，不动演示件）
2. 误领阈值：累计误领满 3 次后 24 小时内不能提交新认领
3. 冒领申诉去重：同一物品同时只允许一张待处理冒领申诉

用法：python e2e-three-gaps.py   （需 $env:PYTHONIOENCODING="utf-8"）
"""
import subprocess
import sys
import time
from datetime import datetime, timedelta

import requests

BASE = "http://localhost/api"
MYSQL = ["docker", "exec", "school-mysql", "mysql", "-uroot", "-proot123456",
         "--default-character-set=utf8mb4", "-N", "-B", "school_lost_found"]

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("PASS  " if ok else "FAIL  ") + name + ("   " + detail if detail else ""))


def sql(query):
    out = subprocess.run(MYSQL + ["-e", query], capture_output=True)
    return out.stdout.decode("utf-8", "ignore").strip()


def login(username, password="123456"):
    r = requests.post(BASE + "/auth/login", json={"username": username, "password": password}, timeout=10)
    r.raise_for_status()
    return {"Authorization": "Bearer " + r.json()["data"]["token"]}


def purge():
    sql("DELETE FROM credit_log WHERE user_id IN (SELECT id FROM user WHERE username LIKE 'E2E3%');")
    sql("DELETE FROM claim_apply WHERE claimer_id IN (SELECT id FROM user WHERE username LIKE 'E2E3%');")
    sql("DELETE FROM dispute WHERE applicant_id IN (SELECT id FROM user WHERE username LIKE 'E2E3%');")
    sql("DELETE FROM user WHERE username LIKE 'E2E3%';")
    sql("DELETE FROM message WHERE title LIKE 'E2E3%';")
    sql("DELETE FROM found_item WHERE title LIKE 'E2E3%';")


def main():
    purge()

    # ---------- 1. 待归还 14 天 / 30 天 ----------
    stamp = datetime.now().strftime("%H%M%S")
    sql("""INSERT INTO found_item (title, category, description, found_location, found_time, item_status,
           founder_id, drop_point_id, published_at, returning_at, perishable, created_at, updated_at)
           VALUES ('E2E3 待归还14天', '其他', '-', '测试点位', NOW(), 7, 4, 1, NOW(),
                   DATE_SUB(NOW(), INTERVAL 15 DAY), 0, NOW(), NOW()),
                  ('E2E3 待归还30天', '其他', '-', '测试点位', NOW(), 7, 4, 1, NOW(),
                   DATE_SUB(NOW(), INTERVAL 31 DAY), 0, NOW(), NOW());""")
    uname = "E2E3" + stamp
    requests.post(BASE + "/auth/register", json={
        "username": uname, "password": "123456", "realName": "E2E测试",
        "studentId": "E2E3" + stamp, "phone": "13000000000"}, timeout=10)
    admin = login("admin")
    r = requests.post(BASE + "/admin/returning/sweep", headers=admin, timeout=20).json()
    data = r.get("data") or {}
    check("待归还巡检：14 天件被催办、30 天件被作废",
          data.get("reminded", 0) >= 1 and data.get("voided", 0) >= 1, str(data))
    row = sql("SELECT item_status, returning_remind_at IS NOT NULL, takedown_reason FROM found_item "
              "WHERE title='E2E3 待归还14天' OR title='E2E3 待归还30天' ORDER BY title;")
    check("待归还：14 天件仍为待归还且已标记催办、30 天件已作废并写明原因",
          row.count("\t") >= 4 and "7\t1" in row and "0\t0" in row, row.replace("\n", " | "))

    # 再跑一次：14 天件不应重复催办
    before = sql("SELECT returning_remind_at FROM found_item WHERE title='E2E3 待归还14天';")
    requests.post(BASE + "/admin/returning/sweep", headers=admin, timeout=20)
    after = sql("SELECT returning_remind_at FROM found_item WHERE title='E2E3 待归还14天';")
    check("待归还：同一件 14 天只催一次（重复跑不改时间）", before == after and before != "")

    # ---------- 2. 误领阈值 ----------
    user = login(uname)
    uid = sql("SELECT id FROM user WHERE username='%s';" % uname)
    sql("""INSERT INTO credit_log (user_id, change_amount, operation_type, reason, created_at)
           VALUES (%s, 0, 'MISCLAIM_COUNT', 'E2E3 计次1', NOW()),
                  (%s, 0, 'MISCLAIM_COUNT', 'E2E3 计次2', NOW()),
                  (%s, 0, 'MISCLAIM_COUNT', 'E2E3 计次3', NOW());""" % (uid, uid, uid))
    item_id = sql("SELECT id FROM found_item WHERE item_status=1 AND founder_id<>%s LIMIT 1;" % uid)
    r = requests.post(BASE + "/claims", json={"itemId": int(item_id), "answer": "E2E3 测试回答"}, headers=user, timeout=15)
    body = r.json()
    check("误领满 3 次：提交认领被拦（409）", body.get("code") == 409 and "误领" in body.get("message", ""),
          "%s %s" % (body.get("code"), body.get("message")))

    sql("UPDATE credit_log SET created_at = DATE_SUB(NOW(), INTERVAL 25 HOUR) "
        "WHERE user_id=%s AND operation_type='MISCLAIM_COUNT';" % uid)
    r = requests.post(BASE + "/claims", json={"itemId": int(item_id), "answer": "E2E3 测试回答"}, headers=user, timeout=15)
    body = r.json()
    check("误领满 3 次但已过 24h：恢复可提交（不再 409 误领）",
          not (body.get("code") == 409 and "误领" in body.get("message", "")),
          "%s %s" % (body.get("code"), body.get("message")))

    # ---------- 3. 冒领申诉去重 ----------
    pair = sql("SELECT i.id FROM found_item i JOIN claim_apply a ON a.item_id=i.id "
               "AND a.apply_status=1 WHERE i.item_status=3 LIMIT 1;")
    if pair:
        body = {"disputeType": "FALSE_CLAIM", "itemId": int(pair), "description": "E2E3 冒领申诉"}
        first = requests.post(BASE + "/disputes", json=body, headers=user, timeout=15).json()
        second = requests.post(BASE + "/disputes", json=body, headers=user, timeout=15).json()
        check("冒领申诉：第一张可提交、第二张被去重拦下",
              first.get("code") == 200 and second.get("code") == 409 and "冒领申诉" in second.get("message", ""),
              "%s / %s %s" % (first.get("code"), second.get("code"), second.get("message")))
    else:
        check("冒领申诉：库里没有可用的已完成订单，跳过", True, "无样本")

    purge()
    print("\n通过 %d 项，失败 %d 项" % (len(PASS), len(FAIL)))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())