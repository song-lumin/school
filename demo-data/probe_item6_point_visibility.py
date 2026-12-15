# -*- coding: utf-8 -*-
"""核查 item6 的点位字段对不同角色是否泄露"""
import json

import requests

BASE = "http://localhost/api"


def login(u):
    r = requests.post(BASE + "/auth/login", json={"username": u, "password": "123456"}, timeout=20).json()
    return r["data"]["token"], r["data"]["user"]


def detail(tag, token):
    r = requests.get(BASE + "/found-items/6", headers={"Authorization": "Bearer " + token}, timeout=20)
    body = r.json()
    d = body.get("data") or {}
    keys = ["id", "title", "itemStatus", "pointLocked", "dropPointName", "pointName",
            "dropPointLocation", "pointLocation", "contactName", "contactPhone",
            "dropPointContact", "pointAdminName", "claimQuestion", "foundLocation"]
    print("[%s] code=%s" % (tag, body.get("code")))
    for k in keys:
        if k in d:
            print("    %s = %r" % (k, d[k]))
    print("    all-keys =", sorted(d.keys()))


for name in ["admin", "user1", "user4", "pointadmin1"]:
    try:
        tk, u = login(name)
        print("\n== %s (id=%s role=%s)" % (name, u.get("id"), u.get("role")))
        detail(name, tk)
    except Exception as e:
        print(name, "ERR", e)

# 匿名
r = requests.get(BASE + "/found-items/6", timeout=20)
print("\n[anonymous] HTTP", r.status_code, json.dumps(r.json(), ensure_ascii=False)[:300])
