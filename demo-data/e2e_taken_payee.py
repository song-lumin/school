# -*- coding: utf-8 -*-
"""取走登记：+1 与通知必须落到「因丢失被终止」的申请人，而不是最后那条路人申请"""
import json
import urllib.error
import urllib.request

BASE = "http://localhost/api"


def login(u):
    req = urllib.request.Request(BASE + "/auth/login",
                                 data=json.dumps({"username": u, "password": "123456"}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read().decode())["data"]["token"]


def call(token, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.urlopen(req)
        return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


zhou = login("pointadmin1")  # 周敏，管 1 号点位
code, text = call(zhou, "PUT", "/drop-points/lost/9002/taken")
print("站点登记取走:", code, text[:200])

print()
print("-- 校验落库 --")
