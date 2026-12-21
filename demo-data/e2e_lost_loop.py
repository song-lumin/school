# -*- coding: utf-8 -*-
"""丢失件收尾闭环 e2e：巡检 / 取走 / 权限 / 状态冲突"""
import requests

B = "http://localhost/api"


def login(u):
    return requests.post(B + "/auth/login", json={"username": u, "password": "123456"}, timeout=15).json()["data"]["token"]


def h(t):
    return {"Authorization": "Bearer " + t}


admin, pa1, pa2, user1 = login("admin"), login("pointadmin1"), login("pointadmin2"), login("user1")

print("== 1. 手动巡检 ==")
r = requests.post(B + "/admin/lost/sweep", headers=h(admin), timeout=40)
print(r.status_code, r.json())

print("== 2. 取走：未找回的物品（item21）应 409 ==")
r = requests.put(B + "/drop-points/lost/21/taken", headers=h(admin), timeout=15)
print(r.status_code, r.json().get("message"))

print("== 3. 取走：已找回的 item20（点位1，admin 代做）==")
r = requests.put(B + "/drop-points/lost/20/taken", headers=h(admin), timeout=20)
print(r.status_code, r.json())

print("== 4. 重复取走 item20 应 409 ==")
r = requests.put(B + "/drop-points/lost/20/taken", headers=h(admin), timeout=15)
print(r.status_code, r.json().get("message"))

print("== 5. 非本站点位管理员（吴涛，管2/4）登记 item203（点位6）应 403 ==")
r = requests.put(B + "/drop-points/lost/203/taken", headers=h(pa2), timeout=15)
print(r.status_code, repr(r.text[:60]) or "(空)")

print("== 6. 本站点位管理员（周敏，管1/3/6）登记 item203 ==")
r = requests.put(B + "/drop-points/lost/203/taken", headers=h(pa1), timeout=20)
print(r.status_code, r.json())

print("== 7. 普通学生调用应 403 ==")
r = requests.put(B + "/drop-points/lost/21/taken", headers=h(user1), timeout=15)
print(r.status_code, repr(r.text[:40]) or "(空)")

print("== 8. 丢失清单回显 ==")
r = requests.get(B + "/drop-points/lost/list", headers=h(admin), params={"state": "all"}, timeout=15)
for it in r.json()["data"]:
    if it["id"] in (20, 21, 203, 220, 221):
        print(" ", it["id"], it["title"][:14], "status=", it["itemStatus"],
              "takenAt=", it.get("takenAt"), "remindAt=", it.get("lostRemindAt"),
              "autoArchivedAt=", it.get("autoArchivedAt"))
