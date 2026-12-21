# -*- coding: utf-8 -*-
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
print("已取件物品判「丢失」:", *call(admin, "PUT", "/disputes/9101/handle",
                                 {"approved": True, "outcome": "STOLEN", "handlerNote": "探针：应被拦下"}))
print("已取件物品点「实物在站」:", *call(admin, "PUT", "/disputes/9101/handle",
                                  {"approved": True, "outcome": "FOUND", "handlerNote": "探针：误报，留档"}))
