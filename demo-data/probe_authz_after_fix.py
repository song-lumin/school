# -*- coding: utf-8 -*-
"""越权修复复测：跨点位读写必须全部 403"""
import json
import urllib.error
import urllib.request

BASE = "http://localhost/api"
PWD = "123456"


def login(username):
    req = urllib.request.Request(
        BASE + "/auth/login",
        data=json.dumps({"username": username, "password": PWD}).encode(),
        headers={"Content-Type": "application/json"},
    )
    body = json.loads(urllib.request.urlopen(req).read().decode())
    return body["data"]["token"]


def call(token, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.urlopen(req)
        return r.status, r.read().decode()[:180]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:180]


wu = login("pointadmin2")   # 吴涛，管 2/4
zhou = login("pointadmin1")  # 周敏，管 1/3/6
admin = login("admin")
stu = login("user1")

cases = [
    ("吴涛 读1号点位盘点", wu, "GET", "/drop-points/1/inventory", None),
    ("吴涛 读1号点位待取件", wu, "GET", "/drop-points/1/pending-pickups", None),
    ("吴涛 读1号点位待巡检", wu, "GET", "/drop-points/1/pending-items", None),
    ("吴涛 确认1号点位item20丢失", wu, "PUT", "/drop-points/1/items/20/lost-confirm", None),
    ("周敏 读2号点位盘点", zhou, "GET", "/drop-points/2/inventory", None),
    ("吴涛 读自己2号点位盘点", wu, "GET", "/drop-points/2/inventory", None),
    ("周敏 读自己1号点位盘点", zhou, "GET", "/drop-points/1/inventory", None),
    ("admin 读1号点位盘点", admin, "GET", "/drop-points/1/inventory", None),
    ("学生 读1号点位盘点", stu, "GET", "/drop-points/1/inventory", None),
]

for name, tok, method, path, body in cases:
    code, text = call(tok, method, path, body)
    print("%-28s HTTP %-4s %s" % (name, code, text.replace("\n", " ")[:120]))

print("\n-- item20 应仍是「已找回」未被动过 --")
code, text = call(admin, "GET", "/drop-points/lost/list?state=all")
data = json.loads(text) if text.strip().startswith("{") is False else None
