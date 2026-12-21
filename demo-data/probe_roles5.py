# -*- coding: utf-8 -*-
import json
import urllib.error
import urllib.request

BASE = "http://localhost/api"


def login(u):
    req = urllib.request.Request(BASE + "/auth/login",
                                 data=json.dumps({"username": u, "password": "123456"}).encode(),
                                 headers={"Content-Type": "application/json"})
    b = json.loads(urllib.request.urlopen(req).read().decode())
    return (b.get("data") or {}).get("token")


def call(token, method, path, body=None):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:  # noqa
        return -1, str(e)


def show(name, st, text, expect):
    try:
        o = json.loads(text)
        print("%-36s HTTP %-4s code=%-4s %-56s %s" % (name, st, o.get("code"), (o.get("message") or "")[:56], expect))
    except Exception:
        print("%-36s HTTP %-4s %-60s %s" % (name, st, text[:60], expect))


u6 = login("user3")
show("认领 item8 答案 501 字", *call(u6, "POST", "/claims", {"itemId": 8, "answer": "蓝" * 501}), "应 400")
show("认领 item8 答案 2 字", *call(u6, "POST", "/claims", {"itemId": 8, "answer": "蓝色"}), "200/低置信")
show("举报别人物品（item8）", *call(u6, "POST", "/reports",
                              {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 8,
                               "description": "探针：描述与实物不符"}), "200")
show("立刻重复举报 item8", *call(u6, "POST", "/reports",
                            {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 8,
                             "description": "探针：再举报一次"}), "409")
show("举报时 itemId 不存在", *call(u6, "POST", "/reports",
                             {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 999999,
                              "description": "探针：野物品"}), "404")
