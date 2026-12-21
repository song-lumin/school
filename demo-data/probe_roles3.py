# -*- coding: utf-8 -*-
"""第三轮：字段越界、日期格式、积分归属可伪造、举报防刷、分页封顶"""
import json
import time
import urllib.error
import urllib.request

BASE = "http://localhost/api"
ROWS = []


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
        return -1, str(e), int((time.time() - t0) * 1000)


def brief(text):
    try:
        o = json.loads(text)
        d = o.get("data")
        if isinstance(d, dict) and "records" in d:
            return "code=%s 共%d条" % (o.get("code"), len(d["records"]))
        if isinstance(d, dict):
            return "code=%s %s" % (o.get("code"), (o.get("message") or json.dumps(d, ensure_ascii=False))[:90])
        return "code=%s %s" % (o.get("code"), (o.get("message") or str(d))[:80])
    except Exception:
        return text[:80].replace("\n", " ")


def probe(group, name, token, method, path, body=None, expect=""):
    st, text, ms = call(token, method, path, body)
    ROWS.append((group, name, st, brief(text), expect, ms))
    return text


u1 = login("user1")   # 张明 id4
u5 = login("user2")   # 李思雨 id5
u6 = login("user3")   # 王浩 id6
admin = login("admin")

base = {"title": "【测试】探针件", "category": "生活用品", "foundLocation": "图书馆",
        "dropPointId": 1, "foundTime": "2026-12-01T10:00:00",
        "claimQuestion": "什么颜色？", "referenceAnswer": "蓝色"}

# 1. 字段越界（DB 长度已查到：answer 500 / title 200 / claimQuestion 500）
probe("越界", "认领答案 600 字（上限 500）", u6, "POST", "/claims",
      {"itemId": 6, "answer": "蓝" * 600}, "应 400")
probe("越界", "标题 201 字（上限 200）", u1, "POST", "/found-items", dict(base, title="水" * 201), "应 400")
probe("越界", "防伪问题 600 字（上限 500）", u1, "POST", "/found-items",
      dict(base, claimQuestion="问" * 600), "应 400")
probe("越界", "描述 70000 字（text 上限 65535）", u1, "POST", "/found-items",
      dict(base, description="描" * 70000), "应 400")

# 2. 日期格式
probe("格式", "foundTime 用空格分隔", u1, "POST", "/found-items",
      dict(base, foundTime="2026-12-01 10:00:00"), "应 400 而不是 500")
probe("格式", "foundTime 用 ISO 带 T", u1, "POST", "/found-items", base, "200")

# 3. 积分归属可伪造
text = probe("归属", "发布时指定 actualFounderId=5", u6, "POST", "/found-items",
             dict(base, title="【测试】挂别人名下", actualFounderId=5), "应拒绝或需确认")
try:
    d = (json.loads(text).get("data") or {})
    ROWS.append(("归属", "返回里的实际拾获者", "-",
                 "id=%s founderId=%s actualFounderId=%s" % (d.get("id"), d.get("founderId"), d.get("actualFounderId")),
                 "落库需核查"))
except Exception:
    pass

# 4. 举报防刷
probe("举报", "首次举报物品6", u6, "POST", "/reports",
      {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 6,
       "description": "探针：描述与实物不符"}, "200")
probe("举报", "立刻重复举报", u6, "POST", "/reports",
      {"reportType": "DESC_MISMATCH", "targetType": "ITEM", "itemId": 6,
       "description": "探针：再举报一次"}, "409")

# 5. 分页封顶
st, text, ms = call(u1, "GET", "/found-items?page=1&size=100000")
ROWS.append(("分页", "size=100000", st, brief(text), "应封顶", ms))
st, text, ms = call(u1, "GET", "/found-items?page=1&size=999999&status=1")
ROWS.append(("分页", "size=999999 + 过滤", st, brief(text), "应封顶", ms))

print("%-6s %-32s %-5s %-52s %-8s %s" % ("分组", "场景", "HTTP", "返回", "耗时ms", "期望"))
print("-" * 140)
for r in ROWS:
    g, n, st, b, e, ms = r
    print("%-6s %-32s %-5s %-52s %-8s %s" % (g, n, st, b, ms, e))
