"""六项补缺的端到端验证脚本（跑在宿主机，直接调用 /api）。

覆盖：
1. 认领审核 SLA 催办（第一次催点位、第二次升级管理员）
2. 举报处置 SLA 催办
3. 物品重新公开时回捞寻物启事（NOTICE_REMATCH）
4. 点位移交（在库物品整体转移 + 通知）
5. 现场取消满 2 次锁 24 小时
6. 无参考答案老物品的批量补题

用完会清理测试数据（临时物品 / 启事 / 举报 / 站内信 / 临时站点）。
"""
import subprocess
import sys
import time

import requests

BASE = "http://localhost/api"
MYSQL = ["docker", "exec", "school-mysql", "mysql", "-uroot", "-proot123456", "-N", "-B",
         "school_lost_found"]
results = []


def sql(q):
    r = subprocess.run(MYSQL + ["-e", q], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def login(username, password="123456"):
    r = requests.post(BASE + "/auth/login", json={"username": username, "password": password}, timeout=30)
    d = r.json().get("data") or {}
    return d.get("token") or d.get("accessToken")


def api(method, path, token=None, **kw):
    headers = {"Authorization": "Bearer " + token} if token else {}
    r = requests.request(method, BASE + path, headers=headers, timeout=60, **kw)
    try:
        body = r.json()
    except Exception:
        body = {"raw": r.text[:200]}
    return r.status_code, body


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS  " if ok else "FAIL  ") + name + ("  | " + detail if detail else ""))


def purge_temp():
    """清掉所有以 E2E 开头的测试数据，可重复执行。"""
    ids = sql("SELECT id FROM found_item WHERE title LIKE 'E2E %'").split("\n")
    ids = [i.strip() for i in ids if i.strip()]
    joined = ",".join(ids) if ids else "0"
    sql(f"DELETE FROM sys_message WHERE related_item_id IN ({joined})")
    sql(f"DELETE FROM claim_apply WHERE item_id IN ({joined})")
    sql(f"DELETE FROM report_log WHERE item_id IN ({joined})")
    sql(f"DELETE FROM hand_in_log WHERE item_id IN ({joined})")
    sql(f"DELETE FROM found_item WHERE id IN ({joined})")
    sql("DELETE FROM lost_notice WHERE title LIKE 'E2E %'")
    sql("DELETE FROM report_log WHERE description='e2e report'")
    sql("DELETE FROM drop_point WHERE name LIKE 'E2E %'")


def main():
    purge_temp()

    admin = login("admin")
    p1 = login("pointadmin1")
    user1 = login("user1")
    if not all([admin, p1, user1]):
        print("登录失败")
        return 1

    # ---------- 0. 造测试物品（点位 1，在站公开，带题） ----------
    sql("INSERT INTO found_item (title,category,description,found_location,found_time,claim_question,"
        "reference_answer,item_status,founder_id,drop_point_id,published_at,created_at,updated_at) VALUES "
        "('E2E Slot Headset','dianzi','black over-ear headset',"
        "'E2E Library 1F','2026-12-17 09:00:00','What color is the ear pad?','Black',1,7,1,NOW(),NOW(),NOW())")
    item_id = int(sql("SELECT MAX(id) FROM found_item"))
    print(f"测试物品 id={item_id}")
    sql(f"INSERT INTO hand_in_log (item_id,drop_point_id,hand_in_status,handed_in_at) VALUES ({item_id},1,2,NOW())")

    # ---------- 1. 现场取消满 2 次锁 24 小时 ----------
    code, body = api("POST", "/claims", user1, json={"itemId": item_id, "answer": "Black"})
    apply_id = (body.get("data") or {}).get("id")
    check("① 首次认领申请提交", code == 200 and apply_id,
          f"applyId={apply_id} conf={(body.get('data') or {}).get('confidenceScore')}")

    api("PUT", f"/claims/{apply_id}/approve", p1)
    code, body = api("PUT", f"/claims/{apply_id}/cancel-pickup", user1)
    c1 = sql(f"SELECT cancel_count, IFNULL(cancel_locked_until,'-') FROM claim_apply WHERE id={apply_id}")
    check("② 现场取消 1 次：计数 +1、不锁", code == 200 and c1.startswith("1\t"), f"cancel_count/until={c1}")

    time.sleep(6)  # 提交锁 5 秒
    code, body = api("POST", "/claims", user1, json={"itemId": item_id, "answer": "Black"})
    apply2 = (body.get("data") or {}).get("id")
    api("PUT", f"/claims/{apply2}/approve", p1)
    api("PUT", f"/claims/{apply2}/cancel-pickup", user1)
    c2 = sql(f"SELECT cancel_count, IFNULL(cancel_locked_until,'NONE') FROM claim_apply WHERE id={apply2}")
    parts = c2.split("\t")
    check("③ 现场取消 2 次：写入 24h 锁定",
          parts[0] == "2" and len(parts) > 1 and parts[1] != "NONE", f"cancel_count/until={c2}")

    time.sleep(6)  # 等提交锁过期，否则测到的是「请勿重复提交」而不是「取消冷却」
    code, body = api("POST", "/claims", user1, json={"itemId": item_id, "answer": "Black"})
    msg = body.get("message") or ""
    check("④ 冷却期内再次申请被拦", body.get("code") == 409 and "取消" in msg,
          f"code={body.get('code')} msg={msg}")

    # ---------- 2. 重新公开回捞寻物启事 ----------
    sql("INSERT INTO lost_notice (title,category,description,lost_location,lost_time,contact_info,"
        "status,publisher_id,created_at,updated_at) VALUES "
        "('E2E Slot Headset','dianzi','lost my over-ear headset','E2E Library 1F',"
        "'2026-12-17 08:30:00','13800000000',0,6,NOW(),NOW())")
    sql(f"UPDATE claim_apply SET cancel_locked_until=NULL WHERE item_id={item_id}")
    time.sleep(6)
    code, body = api("POST", "/claims", user1, json={"itemId": item_id, "answer": "Black"})
    apply3 = (body.get("data") or {}).get("id")
    api("PUT", f"/claims/{apply3}/approve", p1)
    api("PUT", f"/claims/{apply3}/cancel-pickup", user1)
    rematch = sql(f"SELECT COUNT(*) FROM sys_message WHERE biz_type='NOTICE_REMATCH' "
                  f"AND related_item_id={item_id} AND user_id=6")
    check("⑤ 重新公开回捞寻物启事", rematch not in ("0", ""), f"NOTICE_REMATCH 条数={rematch}")

    # ---------- 3. 批量补题（必须没有待审申请，先做） ----------
    sql(f"UPDATE found_item SET claim_question='', reference_answer=NULL WHERE id={item_id}")
    code, body = api("GET", "/drop-points/1/items/no-answer", p1)
    listed = [r["item"]["id"] for r in (body.get("data") or [])]
    check("⑥ 无题清单能查到该物品", item_id in listed, f"清单={listed}")

    code, body = api("POST", "/drop-points/1/items/batch-question", p1, json={"items": [
        {"itemId": item_id, "claimQuestion": "What is written on the inner label?", "referenceAnswer": "E2E-2026"},
        {"itemId": 999999, "claimQuestion": "x", "referenceAnswer": "y"},
    ]})
    d = body.get("data") or {}
    qa = sql(f"SELECT claim_question, IFNULL(reference_answer,'-') FROM found_item WHERE id={item_id}")
    check("⑦ 批量补题：好行写入、坏行跳过",
          d.get("updated") == 1 and d.get("failed") == 1 and "E2E-2026" in qa,
          f"updated={d.get('updated')} failed={d.get('failed')} qa={qa}")

    # ---------- 4. 认领审核 SLA ----------
    sql(f"INSERT INTO claim_apply (item_id,claimer_id,answer,apply_status,reject_count,confidence_score,"
        f"low_confidence,credit_issued,credit_rollback,created_at,updated_at) VALUES "
        f"({item_id},5,'navy',0,0,60,0,0,0,DATE_SUB(NOW(), INTERVAL 26 HOUR),NOW())")
    stale_apply = int(sql(f"SELECT MAX(id) FROM claim_apply WHERE item_id={item_id}"))
    code, body = api("POST", "/admin/claims/escalate", admin)
    n1 = (body.get("data") or 0)
    to_point = sql(f"SELECT COUNT(*) FROM sys_message WHERE biz_type='CLAIM_SLA' "
                   f"AND related_apply_id={stale_apply} AND user_id=2")
    check("⑧ 认领审核 SLA 第一次催点位负责人", n1 >= 1 and to_point == "1",
          f"催办数={n1} 发给点位={to_point}")

    sql(f"UPDATE claim_apply SET review_reminded_at=DATE_SUB(NOW(), INTERVAL 25 HOUR) WHERE id={stale_apply}")
    code, body = api("POST", "/admin/claims/escalate", admin)
    to_admin = sql(f"SELECT COUNT(*) FROM sys_message WHERE biz_type='CLAIM_SLA' "
                   f"AND related_apply_id={stale_apply} AND user_id=1")
    check("⑨ 第二次升级提醒系统管理员", to_admin == "1", f"发给管理员={to_admin}")

    # ---------- 5. 举报处置 SLA ----------
    sql("INSERT INTO report_log (reporter_id,target_type,item_id,report_type,description,status,created_at) "
        f"VALUES (4,'ITEM',{item_id},'DESC_MISMATCH','e2e report',0,DATE_SUB(NOW(), INTERVAL 26 HOUR))")
    code, body = api("POST", "/admin/reports/escalate", admin)
    n2 = (body.get("data") or 0)
    rep_msg = sql(f"SELECT COUNT(*) FROM sys_message WHERE biz_type='REPORT_SLA' "
                  f"AND related_item_id={item_id} AND user_id=1")
    check("⑩ 举报处置 SLA 催办管理员", n2 >= 1 and rep_msg != "0", f"催办数={n2} 站内信={rep_msg}")

    # ---------- 6. 点位移交（用两个临时站点，避免把演示数据搬走） ----------
    sql("INSERT INTO drop_point (name,location,admin_id,has_camera,status) VALUES "
        "('E2E From Point','E2E A',2,0,1),('E2E To Point','E2E B',3,0,1)")
    from_id = int(sql("SELECT id FROM drop_point WHERE name='E2E From Point'"))
    to_id = int(sql("SELECT id FROM drop_point WHERE name='E2E To Point'"))
    sql("INSERT INTO found_item (title,category,description,found_location,found_time,claim_question,"
        "reference_answer,item_status,founder_id,drop_point_id,published_at,created_at,updated_at) VALUES "
        f"('E2E Transfer Cup','shenghuo','steel cup','E2E Lab','2026-12-17 09:00:00','',NULL,1,7,{from_id},NOW(),NOW(),NOW())")
    move_item = int(sql("SELECT MAX(id) FROM found_item"))
    sql(f"INSERT INTO hand_in_log (item_id,drop_point_id,hand_in_status,handed_in_at) VALUES ({move_item},{from_id},2,NOW())")

    code, body = api("POST", f"/drop-points/{from_id}/transfer", p1,
                     json={"toPointId": to_id, "reason": "e2e transfer"})
    moved = (body.get("data") or {}).get("count")
    now_point = sql(f"SELECT drop_point_id FROM found_item WHERE id={move_item}")
    now_log = sql(f"SELECT drop_point_id FROM hand_in_log WHERE item_id={move_item}")
    msg_cnt = sql(f"SELECT COUNT(*) FROM sys_message WHERE biz_type='POINT_TRANSFER' "
                  f"AND related_item_id={move_item}")
    check("⑪ 点位移交：只搬在库物品，物品与送交记录一起走",
          code == 200 and moved == 1 and now_point == str(to_id) and now_log == str(to_id),
          f"移交数={moved} 物品现属点位={now_point}(应={to_id}) 送交记录={now_log}")
    check("⑫ 拾获者与新站点都收到通知", msg_cnt != "0", f"POINT_TRANSFER 站内信={msg_cnt}")

    # ---------- 清理 ----------
    purge_temp()
    left = sql("SELECT COUNT(*) FROM found_item WHERE title LIKE 'E2E %'")
    print(f"清理完成，残留测试物品={left}")

    ok = sum(1 for _, o, _ in results if o)
    print(f"\n结果：{ok}/{len(results)} 通过")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())