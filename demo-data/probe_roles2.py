# -*- coding: utf-8 -*-
"""第二轮：把混淆项拆开，专探异常输入、越权读、状态机死角、展示矛盾"""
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
            return "code=%s %s" % (o.get("code"), (o.get("message") or "")[:60])
        return "code=%s %s" % (o.get("code"), (str(d) if d is not None else o.get("message") or "")[:70])
    except Exception:
        return text[:80].replace("\n", " ")


def probe(group, name, token, method, path, body=None, expect=""):
    st, text, ms = call(token, method, path, body)
    ROWS.append((group, name, st, brief(text), expect, ms))
    return text


u1 = login("user1")      # 张明 id4，9301/9302/9303/9304 的发布人
u5 = login("user2")      # 李思雨 id5，9302/9303 的申请人
u6 = login("user3")      # 王浩 id6，与本组夹具无关
pa = login("pointadmin1")
admin = login("admin")

# 1. 答案长度/内容
probe("输入", "答案 100KB（u6 非发布人）", u6, "POST", "/claims", {"itemId": 9301, "answer": "蓝" * 100000}, "应限长")
probe("输入", "敏感词答案", u6, "POST", "/claims", {"itemId": 9301, "answer": "傻逼一个"}, "400")
probe("输入", "只有空格答案", u6, "POST", "/claims", {"itemId": 9301, "answer": "    "}, "400")

# 2. 越权读
probe("越权读", "路人读别人申请详情", u6, "GET", "/claims/9302", "403")
probe("越权读", "路人驳回别人申请", u6, "PUT", "/claims/9301/reject", {"reason": "x"}, "403")
probe("越权读", "路人看别人物品的申请列表", u6, "GET", "/found-items/9304/claims?itemId=9304", "403")

# 3. 已取走件仍在丢失清单（展示矛盾）
probe("展示", "已取走的件详情还能看", u6, "GET", "/found-items/9303", "不应展示成「丢失」")
text = probe("展示", "丢失清单里已取走件长什么样", pa, "GET", "/drop-points/lost/list?state=all", "应能区分已取走")
try:
    arr = json.loads(text).get("data") or []
    for it in arr:
        if it.get("id") == 9303:
            ROWS.append(("展示", "9303 丢失清单字段", "-",
                         "status=%s takenAt=%s lostRecoveredAt=%s" % (it.get("itemStatus"), it.get("takenAt"), it.get("lostRecoveredAt")), "有 takenAt"))
except Exception:
    pass

# 4. 取件与状态机
probe("状态机", "本人读取自己的待取件申请", u5, "GET", "/claims/9302", "200")
probe("状态机", "取件（带照片签名）", u5, "PUT", "/claims/9302/pickup",
      {"pickupPhoto": "p.jpg", "pickupSignature": "s.png"}, "200")
probe("状态机", "同一笔再取一次", u5, "PUT", "/claims/9302/pickup",
      {"pickupPhoto": "p.jpg", "pickupSignature": "s.png"}, "409")
probe("状态机", "物品已取件后审核另一条申请", u1, "PUT", "/claims/9303/approve", "409")
probe("状态机", "已取件后取消待取件", u5, "PUT", "/claims/9302/cancel-pickup", "409")
probe("状态机", "归档件还能否被认领", u6, "POST", "/claims", {"itemId": 9302, "answer": "白色"}, "409")

# 5. 发布：越权字段、超长、未来时间
probe("发布", "传 founderId=5 想嫁祸", u1, "POST", "/found-items",
      {"title": "【测试】伪造发布人B", "category": "生活用品", "foundLocation": "图书馆",
       "dropPointId": 1, "foundTime": "2026-12-01 10:00:00",
       "claimQuestion": "q", "referenceAnswer": "a", "founderId": 5}, "忽略字段")
probe("发布", "标题 500 字", u1, "POST", "/found-items",
      {"title": "水" * 500, "category": "生活用品", "foundLocation": "图书馆",
       "dropPointId": 1, "foundTime": "2026-12-01 10:00:00",
       "claimQuestion": "q", "referenceAnswer": "a"}, "应限长")
probe("发布", "拾取时间设成 2099 年", u1, "POST", "/found-items",
      {"title": "【测试】未来时间件", "category": "生活用品", "foundLocation": "图书馆",
       "dropPointId": 1, "foundTime": "2099-01-01 00:00:00",
       "claimQuestion": "q", "referenceAnswer": "a"}, "应校验")
probe("发布", "投放点填不存在的 9999", u1, "POST", "/found-items",
      {"title": "【测试】野点位", "category": "生活用品", "foundLocation": "图书馆",
       "dropPointId": 9999, "foundTime": "2026-12-01 10:00:00",
       "claimQuestion": "q", "referenceAnswer": "a"}, "404/400")

# 6. 参数与性能
st, _, ms = call(u1, "GET", "/found-items?page=1&size=100000")
ROWS.append(("参数", "size=100000 耗时", st, "共 %d ms" % ms, "应封顶(<=100)", ms))
probe("参数", "size=-5", u1, "GET", "/found-items?page=1&size=-5", "兜底")
probe("参数", "超深分页 page=99999", u1, "GET", "/found-items?page=99999&size=20", "返回空页")

# 7. 举报防刷
probe("举报", "对同一物品重复举报", u6, "POST", "/reports",
      {"itemId": 6, "reportType": "FALSE_PUBLISH", "description": "测试举报A"}, "400/200")
probe("举报", "立刻再举报一次", u6, "POST", "/reports",
      {"itemId": 6, "reportType": "FALSE_PUBLISH", "description": "测试举报B"}, "409")

print("%-6s %-34s %-5s %-42s %-8s %s" % ("分组", "场景", "HTTP", "返回", "耗时ms", "期望"))
print("-" * 130)
for g, n, st, b, e, ms in ROWS:
    print("%-6s %-34s %-5s %-42s %-8s %s" % (g, n, st, b, ms, e))
