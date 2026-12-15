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
        return r.status, r.read().decode()[:240]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:240]


admin = login("admin")
body = {"approved": True, "outcome": "STOLEN", "itemDispose": "LOST", "handlerNote": "探针：已取件不判丢失"}
print("已取件工单#3 判丢失:", *call(admin, "PUT", "/disputes/3/handle", body))
