# -*- coding: utf-8 -*-
"""认领单兜底对账：物品已下架还挂着的申请应被终止并通知"""
import json
import urllib.error
import urllib.request

BASE = "http://localhost/api"


def login(u):
    req = urllib.request.Request(BASE + "/auth/login",
                                 data=json.dumps({"username": u, "password": "123456"}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read().decode())["data"]["token"]


def call(token, method, path):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Authorization", "Bearer " + token)
    try:
        r = urllib.request.urlopen(req)
        return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


admin = login("admin")
stu = login("user4")
print("学生调用     ", *call(stu, "POST", "/admin/claims/reconcile"))
print("admin 对账   ", *call(admin, "POST", "/admin/claims/reconcile")[:1],
      call(admin, "POST", "/admin/claims/reconcile")[1][:150])
print("再跑一次      ", call(admin, "POST", "/admin/claims/reconcile")[1][:120])
