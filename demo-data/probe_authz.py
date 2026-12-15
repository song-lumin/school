# -*- coding: utf-8 -*-
"""越权与状态机探针：点位管理员跨点位操作、跨点位读清单"""
import requests

B = "http://localhost/api"


def login(u):
    return requests.post(B + "/auth/login", json={"username": u, "password": "123456"}, timeout=15).json()["data"]["token"]


pa2 = login("pointadmin2")   # 吴涛，管 2 / 4 号点位
pa1 = login("pointadmin1")   # 周敏，管 1 / 3 / 6 号点位
H2 = {"Authorization": "Bearer " + pa2}
H1 = {"Authorization": "Bearer " + pa1}

print("== A. 吴涛（管2/4）读 1 号点位在库清单 ==")
r = requests.get(B + "/drop-points/1/inventory", headers=H2, timeout=15)
print(r.status_code, (str(len(r.json().get("data") or [])) + " 条") if r.status_code == 200 else r.text[:60])

print("== B. 吴涛读 1 号点位待投放清单 ==")
r = requests.get(B + "/drop-points/1/pending-items", headers=H2, timeout=15)
print(r.status_code, (str(len(r.json().get("data") or [])) + " 条") if r.status_code == 200 else r.text[:60])

print("== C. 吴涛读 1 号点位待取件清单 ==")
r = requests.get(B + "/drop-points/1/pending-pickups", headers=H2, timeout=15)
print(r.status_code, (str(len(r.json().get("data") or [])) + " 条") if r.status_code == 200 else r.text[:60])

print("== D. 吴涛对 1 号点位物品点「找回」（item20，已找回，看是否被拦在权限而不是状态上）==")
r = requests.put(B + "/drop-points/1/items/20/lost-recovered", headers=H2, timeout=15)
print(r.status_code, r.json().get("code"), r.json().get("message"))

print("== E. 吴涛对 1 号点位物品点「确认丢失」（item20 状态不符，看报的是权限还是状态）==")
r = requests.put(B + "/drop-points/1/items/20/lost-confirm", headers=H2, timeout=15)
print(r.status_code, r.json().get("code"), r.json().get("message"))

print("== F. 吴涛读 6 号点位的丢失清单（只应看到自己点位的）==")
r = requests.get(B + "/drop-points/lost/list", headers=H2, timeout=15)
print(r.status_code, [x["id"] for x in (r.json().get("data") or [])])

print("== G. 吴涛读站点 1 的督办处置入口（应被拒）==")
r = requests.get(B + "/drop-points/site-liabilities", headers=H2, timeout=15)
print(r.status_code, [x["id"] for x in (r.json().get("data") or [])])

print("== H. 周敏（管1/3/6）读站点 2 在库清单 ==")
r = requests.get(B + "/drop-points/2/inventory", headers=H1, timeout=15)
print(r.status_code, (str(len(r.json().get("data") or [])) + " 条") if r.status_code == 200 else r.text[:60])
