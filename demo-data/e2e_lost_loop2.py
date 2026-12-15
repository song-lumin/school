# -*- coding: utf-8 -*-
"""③ 全通知  ④ 只结算一次：验证"""
import requests

B = "http://localhost/api"
admin = requests.post(B + "/auth/login", json={"username": "admin", "password": "123456"}, timeout=15).json()["data"]["token"]
H = {"Authorization": "Bearer " + admin}

print("== A. 找回 item221，两名被终止的申请人是否都收到通知 ==")
r = requests.put(B + "/drop-points/6/items/221/lost-recovered", headers=H, timeout=20)
print(r.status_code, r.json()["message"])

print("== B. 取走 item222（该申请人已拿过跑空补偿 +1）==")
r = requests.put(B + "/drop-points/lost/222/taken", headers=H, timeout=20)
print(r.status_code, r.json()["message"])

print("== C. 丢失清单回显 ==")
r = requests.get(B + "/drop-points/lost/list", headers=H, params={"state": "all"}, timeout=15)
for it in r.json()["data"]:
    if it["id"] in (221, 222):
        print(" ", it["id"], it["title"][:16], "status=", it["itemStatus"],
              "takenAt=", it.get("takenAt"), "recoveredAt=", it.get("lostRecoveredAt"))
