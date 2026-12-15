# -*- coding: utf-8 -*-
"""三个视角对照：系统仪表盘 / 各站点库存统计 / 库内真实分布"""
import json
import urllib.request
from collections import Counter

API = "http://localhost/api"


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())["data"]


def login(u):
    return call("POST", "/auth/login", body={"username": u, "password": "123456"})["token"]


tok = login("admin")
dash = call("GET", "/admin/dashboard", tok)
print("系统仪表盘: totalItems=%s publicItems=%s pickedUpItems=%s totalClaims=%s successClaims=%s"
      % (dash["totalItems"], dash["publicItems"], dash["pickedUpItems"], dash["totalClaims"], dash["successClaims"]))

print("\n站点 | 接口行数 | 接口状态分布 | 页面四张卡片(待投放/已投放/已领取保障期内/在站实物数)")
for p in call("GET", "/drop-points", tok):
    inv = call("GET", "/drop-points/%s/inventory" % p["id"], tok)
    c = Counter(r["item"]["itemStatus"] for r in inv)
    # 复算点位页 stats：排除 isArchived 行
    pending = placed = picked = 0
    for r in inv:
        st = r["item"]["itemStatus"]
        wi = r.get("handInStatus")
        if st == 6:
            pending += 1
        if st in (1, 2):
            placed += 1
        if st == 3:
            picked += 1
    print("站%s %s | %d 行 | %s | 待投放%d 已投放%d 已领取%d 在站%d"
          % (p["id"], p["name"], len(inv), dict(sorted(c.items())), pending, placed, picked, placed - picked))
