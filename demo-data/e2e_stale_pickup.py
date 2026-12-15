# -*- coding: utf-8 -*-
"""超期未取件释放：接口 + 状态流转验证"""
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
        return r.status, r.read().decode()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


admin = login("admin")
stu = login("user1")

print("学生调释放接口      ", *call(stu, "POST", "/admin/pickups/release-stale?days=30"))
print("admin 30天(应释放1笔)", *call(admin, "POST", "/admin/pickups/release-stale?days=30"))
print("再跑一次(应0笔)     ", *call(admin, "POST", "/admin/pickups/release-stale?days=30"))

# 被释放的申请人应该收到站内信
codes = []
for tok, who in ((login("user2"), "李思雨"),):
    body = json.loads(call(tok, "GET", "/messages?page=1&size=3")[1])
    rows = (body.get("data") or {}).get("records") or body.get("data") or []
    for r in rows[:3]:
        print("  消息 %s | %s | %s" % (who, r.get("title"), r.get("createdAt")))
