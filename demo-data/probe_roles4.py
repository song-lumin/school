# -*- coding: utf-8 -*-
"""第三轮补测：答案越界、举报防刷、分页封顶"""
import json
import time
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
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read().decode(), int((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), int((time.time() - t0) * 1000)
    except Exception as e:  # noqa
        return -1, str(e), 0


def show(name, st, text, ms, expect):
    try:
        o = json.loads(text)
        d = o.get("data")
        if isinstance(d, dict) and "records" in d:
            body = "code=%s 返回%d条 total=%s" % (o.get("code"), len(d["records"]), d.get("total"))
        elif isinstance(d, dict):
            body = "code=%s %s" % (o.get("code"), (o.get("message") or json.dumps(d, ensure_ascii=False))[:70])
        else:
            body = "code=%s %s" % (o.get("code"), (o.get("message") or str(d))[:70])
    except Exception:
        body = text[:70].replace("\n", " ")
    print("%-34s HTTP %-4s %-58s %4sms  %s" % (name, st, body, ms, expect))


u5 = login("user2")
u6 = login("user3")

show("答案 600 字（上限 500）", *call(u5, "POST", "/claims", {"itemId": 6, "answer": "蓝" * 600}),
     "应 400")
show("答案 501 字（刚好越 1 字）", *call(u5, "POST", "/claims", {"itemId": 6, "answer": "蓝" * 501}),
     "应 400")

show("首次举报物品6", *call(u6, "POST", "/reports",
                        {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 6,
                         "description": "探针：描述与实物不符"}), "200")
show("立刻重复举报", *call(u6, "POST", "/reports",
                      {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 6,
                       "description": "探针：再举报一次"}), "409")

show("size=100000", *call(u5, "GET", "/found-items?page=1&size=100000"), "应封顶")
show("size=999999 + 过滤", *call(u5, "GET", "/found-items?page=1&size=999999&status=1"), "应封顶")
show("size=-5", *call(u5, "GET", "/found-items?page=1&size=-5"), "兜底")
show("page=99999（深分页）", *call(u5, "GET", "/found-items?page=99999&size=20"), "空页")
