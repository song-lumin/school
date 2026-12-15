# -*- coding: utf-8 -*-
"""单件催办接口 e2e：admin 提醒 / 无待审返回 0 / 学生 403"""
import requests

BASE = "http://localhost/api"


def login(username):
    r = requests.post(BASE + "/auth/login", json={"username": username, "password": "123456"}, timeout=15)
    j = r.json()
    return j["data"]["token"]


def h(t):
    return {"Authorization": "Bearer " + t}


admin = login("admin")
user1 = login("user1")

# 1. 有待审核认领的物品（item8 上有 apply14 待审）
r = requests.post(BASE + "/admin/items/8/remind-claims", headers=h(admin), timeout=15)
print("item8 提醒 ->", r.status_code, r.json())

# 2. 没有待审核认领的物品（item6）
r = requests.post(BASE + "/admin/items/6/remind-claims", headers=h(admin), timeout=15)
print("item6 提醒 ->", r.status_code, r.json())

# 3. 不存在的物品
r = requests.post(BASE + "/admin/items/999999/remind-claims", headers=h(admin), timeout=15)
print("不存在 ->", r.status_code, r.json())

# 4. 普通学生越权
r = requests.post(BASE + "/admin/items/8/remind-claims", headers=h(user1), timeout=15)
print("user1 越权 ->", r.status_code, r.json())

# 5. 看收件人有没有收到消息（item8 发布人）
r = requests.get(BASE + "/admin/users", headers=h(admin), params={"keyword": "", "page": 1, "size": 50}, timeout=15)
print("用户数 ->", r.json()["data"]["total"])
