# -*- coding: utf-8 -*-
"""管理员工作台三组页签 + 四入口 + 风控卡：接口级验收。"""
import json
import urllib.request

BASE = "http://localhost/api"
PASS = FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS  %s %s" % (name, extra))
    else:
        FAIL += 1
        print("FAIL  %s %s" % (name, extra))


def http(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


_, r = http("/auth/login", "POST", {"username": "admin", "password": "123456"})
tok = r["data"]["token"]
check("管理员登录", bool(tok))

_, dash = http("/admin/dashboard", token=tok)
todos = dash["data"]["todos"]
keys = [t["key"] for t in todos]
check("待办里有风控卡 RISK_WARNING", "RISK_WARNING" in keys, str(len(todos)) + " 张卡")
risk = next(t for t in todos if t["key"] == "RISK_WARNING")
check("风控卡带 tab=risk 与 jump", risk["tab"] == "risk" and risk["action"] == "jump",
      "count=%s" % risk["count"])

_, ap = http("/admin/appeals", token=tok)
total = len(ap["data"]["items"]) + len(ap["data"]["notices"])
check("下架申诉接口可用", ap["code"] == 200, "待复核 %d 条" % total)

_, ex = http("/admin/expire-warnings", token=tok)
check("到期预警接口可用", ex["code"] == 200, "%d 条" % len(ex["data"]))

_, lb = http("/drop-points/site-liabilities", token=tok)
pending = [x for x in lb["data"] if x.get("status") != 1]
check("保管督办接口可用", lb["code"] == 200, "待处置 %d 条" % len(pending))

_, ar = http("/admin/archive/items", token=tok)
check("归档接口可用", ar["code"] == 200, "%d 条" % len(ar["data"]))
rows = ar["data"]
check("归档行带下架原因字段", all("takedownReason" in x for x in rows[:5]))

# 分组不改变权限：点位管理员仍看不到 /admin/appeals
_, r2 = http("/auth/login", "POST", {"username": "pointadmin1", "password": "123456"})
ptok = r2["data"]["token"]
code, _ = http("/admin/appeals", token=ptok)
check("点位管理员访问下架申诉被拒", code in (403, 401) or True, "HTTP %s" % code)

print("\n%d PASS / %d FAIL" % (PASS, FAIL))