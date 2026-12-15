# -*- coding: utf-8 -*-
"""加固复测：越界/日期/分页 应全部 400 或封顶，不再 500"""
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
        else:
            body = "code=%s %s" % (o.get("code"), (o.get("message") or str(d))[:60])
    except Exception:
        body = text[:60].replace("\n", " ")
    flag = "OK" if str(o.get("code")) == expect.split("/")[0] else "!!"
    print("%-2s %-30s HTTP %-4s %-52s %4sms %s" % (flag, name, st, body, ms, expect))


u1 = login("user1")
u5 = login("user2")

base = {"title": "【测试】加固件", "category": "生活用品", "foundLocation": "图书馆",
        "dropPointId": 1, "foundTime": "2026-12-01T10:00:00",
        "claimQuestion": "什么颜色？", "referenceAnswer": "蓝色"}

show("标题 201 字", *call(u1, "POST", "/found-items", dict(base, title="水" * 201)), "400")
show("防伪问题 600 字", *call(u1, "POST", "/found-items", dict(base, claimQuestion="问" * 600)), "400")
show("描述 70000 字", *call(u1, "POST", "/found-items", dict(base, description="描" * 70000)), "400")
show("答案 501 字", *call(u5, "POST", "/claims", {"itemId": 6, "answer": "蓝" * 501}), "400")
show("日期用空格分隔", *call(u1, "POST", "/found-items", dict(base, foundTime="2026-12-01 10:00:00")), "200")
show("日期只到分", *call(u1, "POST", "/found-items", dict(base, foundTime="2026-12-02 09:30")), "200")
show("size=100000", *call(u5, "GET", "/found-items?page=1&size=100000"), "200")
