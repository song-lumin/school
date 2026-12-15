# -*- coding: utf-8 -*-
"""站点保管督办端到端验证：
1) admin 认定 item21 保管不当 -> 生成督办单、点位负责人收到通知、物品状态与积分零变动
2) 非丢失件 / 点位管理员越权 都要被挡住
3) 点位管理员把 item20 的督办标记已处置 -> 状态闭环、admin 收到回执
"""
import json
import sys

import requests

BASE = "http://localhost/api"


def login(username, password="123456"):
    r = requests.post(BASE + "/auth/login", json={"username": username, "password": password}, timeout=20)
    data = r.json()
    if data.get("code") != 200:
        raise SystemExit("login failed %s: %s" % (username, data))
    return data["data"]["token"], data["data"]["user"]["id"]


def h(token):
    return {"Authorization": "Bearer " + token, "Content-Type": "application/json"}


def show(tag, resp):
    try:
        body = resp.json()
    except Exception:
        body = {"raw": resp.text[:200]}
    print("[%s] HTTP %s -> %s" % (tag, resp.status_code, json.dumps(body, ensure_ascii=False)[:400]))
    return body


def main():
    admin_token, admin_id = login("admin")
    point_token, point_id = login("pointadmin1")
    print("admin_id=%s point_admin_id=%s" % (admin_id, point_id))

    # 0. 认定前：丢失清单里 item21 没有督办
    r = requests.get(BASE + "/drop-points/lost/list", params={"state": "all"}, headers=h(admin_token), timeout=20)
    rows = show("lost-list-before", r)["data"]
    before = {row["id"]: row for row in rows}
    print("   item21 liability before:", before.get(21, {}).get("liabilityId"))
    print("   item21 itemStatus:", before.get(21, {}).get("itemStatus"))

    # 1. 非丢失件不能认定
    r = requests.post(BASE + "/drop-points/lost/7/liability", json={}, headers=h(admin_token), timeout=20)
    show("non-lost-item", r)

    # 2. 点位管理员越权
    r = requests.post(BASE + "/drop-points/lost/21/liability", json={}, headers=h(point_token), timeout=20)
    show("point-admin-forbidden", r)

    # 3. admin 认定 item21 保管不当
    r = requests.post(BASE + "/drop-points/lost/21/liability", json={}, headers=h(admin_token), timeout=20)
    created = show("flag-item21", r)["data"]
    liability_21 = created["id"]
    print("   -> liability id=%s point=%s status=%s" % (liability_21, created["pointName"], created["status"]))

    # 4. 重复认定要挡住
    r = requests.post(BASE + "/drop-points/lost/21/liability", json={}, headers=h(admin_token), timeout=20)
    show("duplicate", r)

    # 5. 清单回显
    r = requests.get(BASE + "/drop-points/lost/list", params={"state": "all"}, headers=h(admin_token), timeout=20)
    after = {row["id"]: row for row in show("lost-list-after", r)["data"]}
    print("   item21 liabilityId=%s status=%s" % (after[21]["liabilityId"], after[21]["liabilityStatus"]))
    print("   item21 itemStatus=%s (应与认定前一致)" % after[21]["itemStatus"])

    # 6. 点位负责人收到督办消息
    r = requests.get(BASE + "/messages", params={"page": 1, "size": 5}, headers=h(point_token), timeout=20)
    msgs = show("point-messages", r)["data"]["records"]
    hit = [m for m in msgs if "督办" in (m.get("title") or "")]
    print("   点位首条消息:", msgs[0].get("title") if msgs else None)
    print("   命中督办消息:", hit[0].get("title") if hit else "NONE")
    if hit:
        print("   正文:", hit[0].get("content"))

    # 7. item20 走完整闭环：认定 -> 点位处置 -> 回执
    r = requests.post(BASE + "/drop-points/lost/20/liability", json={}, headers=h(admin_token), timeout=20)
    created20 = show("flag-item20", r)["data"]
    liability_20 = created20["id"]
    r = requests.put(BASE + "/drop-points/site-liabilities/%s/resolve" % liability_20,
                     json={"description": "站点已说明保管经过并完成赔偿/整改"},
                     headers=h(point_token), timeout=20)
    show("resolve-item20", r)
    r = requests.get(BASE + "/drop-points/site-liabilities", headers=h(admin_token), timeout=20)
    rows = show("liability-list", r)["data"]
    for row in rows:
        print("   #%s item=%s %s status=%s note=%s" % (
            row["id"], row["itemId"], row["pointName"], row["status"], row.get("handleNote")))
    r = requests.get(BASE + "/messages", params={"page": 1, "size": 3}, headers=h(admin_token), timeout=20)
    msgs = show("admin-messages", r)["data"]["records"]
    print("   admin 首条消息:", msgs[0].get("title") if msgs else None)

    print("KEEP liability_21=%s (演示保留：督办中)" % liability_21)
    print("CLEANUP liability_20=%s (测试用，稍后删除)" % liability_20)


if __name__ == "__main__":
    sys.exit(main())
