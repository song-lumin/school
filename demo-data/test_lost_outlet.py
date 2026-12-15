# -*- coding: utf-8 -*-
"""丢失待查两个出口的端到端测试：真调接口，验证状态流转"""
import json
import urllib.request

BASE = "http://localhost/api"


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


st, res = call("POST", "/auth/login", body={"username": "pointadmin1", "password": "123456"})
print("login", st, str(res)[:120])
token = res["data"]["token"]
uid = res["data"]["user"]["id"]
print("userId", uid)

st, res = call("GET", "/drop-points", token)
points = [p for p in res["data"] if p["adminId"] == uid]
print("my points", [(p["id"], p["name"]) for p in points])

st, inv = call("GET", "/drop-points/6/inventory", token)
lost = [(r["item"]["id"], r["item"]["title"], r["item"]["itemStatus"]) for r in inv["data"] if r["item"]["itemStatus"] == 8]
print("status8 in point6:", lost)

# 1) 已找回：8 -> 1
st, res = call("PUT", "/drop-points/6/items/21/lost-recovered", token)
print("lost-recovered", st, res)
st, inv = call("GET", "/drop-points/6/inventory", token)
row = [r for r in inv["data"] if r["item"]["id"] == 21][0]
print("item21 after:", row["item"]["itemStatus"], "publishedAt", row["item"].get("publishedAt"), "expireWarn", row["item"].get("expireWarningSent"))

# 2) 确认丢失：8 -> 4
st, res = call("PUT", "/drop-points/6/items/203/lost-confirm", token)
print("lost-confirm", st, res)
st, inv = call("GET", "/drop-points/6/inventory", token)
row = [r for r in inv["data"] if r["item"]["id"] == 203]
print("item203 in inventory?", bool(row), row[0]["item"]["itemStatus"] if row else None)

# 3) 幂等/防误用：对已归档的 203 再点找回，应 409
st, res = call("PUT", "/drop-points/6/items/203/lost-recovered", token)
print("recover archived ->", st, str(res)[:140])

# 4) 站点不匹配：用 pointadmin1 操作站点 1 的物品应 400/403
st, res = call("PUT", "/drop-points/1/items/21/lost-recovered", token)
print("wrong point ->", st, str(res)[:140])

# 5) 消息落地
st, res = call("GET", "/messages?page=1&size=8", token)
print("messages", st, str(res)[:400])
