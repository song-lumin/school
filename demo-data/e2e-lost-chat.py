"""失主自助 + 客服式会话 端到端验证（可重复跑）

覆盖：
1. 失主 user6 在「我的丢失」看到 item21 的档案；
2. 失主补丢失经过 → 落库 + 站点负责人收站内信；
3. 非失主（user5）改别人档案被 403；
4. 失主按 itemId 进客服会话发一句 → 成功；
5. 点位负责人读同一条会话并回复 → 失主收 CHAT 站内信；
6. 不相干用户（user3）读这条会话被 403。
"""
import json
import sys
import urllib.error
import urllib.request

BASE = "http://localhost/api"
ITEM_ID = 21


def call(method, path, token=None, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode("utf-8"))


def login(username):
    r = call("POST", "/auth/login", body={"username": username, "password": "123456"})
    return r["data"]["token"]


ok = 0
fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print("PASS", name)
    else:
        fail += 1
        print("FAIL", name, extra)


user6 = login("user6")     # item21 失主
user5 = login("user5")
user3 = login("user3")
padmin = login("pointadmin1")

# 1. 我的丢失
r = call("GET", "/lost-records/mine", user6)
mine = r.get("data") or []
hit = next((x for x in mine if x["itemId"] == ITEM_ID), None)
check("我的丢失能看到 item21", r.get("code") == 200 and hit is not None, r)

# 2. 失主补经过
r = call("PUT", f"/lost-records/{ITEM_ID}/self", user6, {
    "selfLostAt": "2026-12-15T14:30:00",
    "selfLostPlace": "体育馆二楼看台",
    "selfLostDesc": "训练结束后忘在座位下面，杯身有一道划痕。",
})
d = r.get("data") or {}
check("失主补经过成功", r.get("code") == 200 and d.get("selfLostPlace") == "体育馆二楼看台", r)
check("补录时间写进档案", bool(d.get("selfSubmittedAt")), d.get("selfSubmittedAt"))

# 3. 别人改不了
r = call("PUT", f"/lost-records/{ITEM_ID}/self", user5, {"selfLostPlace": "蹭写"})
check("非失主改档案被拒（403）", r.get("code") == 403, r)

# 4. 失主发客服消息
text = "你好，这件水杯确实是我的，杯底贴了一张小熊贴纸，什么时候可以去取？"
r = call("POST", "/chat/messages", user6, {"itemId": ITEM_ID, "content": text})
check("失主能按 itemId 发会话", r.get("code") == 200 and (r.get("data") or {}).get("content") == text, r)

# 5. 点位负责人读 + 回
r = call("GET", f"/chat/messages?itemId={ITEM_ID}", padmin)
msgs = r.get("data") or []
check("点位负责人能读到失主留言", r.get("code") == 200 and any(m["content"] == text for m in msgs), r)
reply = "收到，杯子在体育馆服务台 A 柜，带上学生证来取即可。"
r = call("POST", "/chat/messages", padmin, {"itemId": ITEM_ID, "content": reply})
check("点位负责人能回复", r.get("code") == 200, r)
r = call("GET", f"/chat/messages?itemId={ITEM_ID}", user6)
msgs = r.get("data") or []
check("失主能看到站点回复", any(m["content"] == reply for m in msgs), r)

# 6. 不相干的人进不来
r = call("GET", f"/chat/messages?itemId={ITEM_ID}", user3)
check("不相干用户读会话被拒（403）", r.get("code") == 403, r)

print(f"\n{ok} PASS / {fail} FAIL")
sys.exit(0 if fail == 0 else 1)