# -*- coding: utf-8 -*-
"""角色扮演 + 异常情景探针：学生 / 路人 / 点位管理员 / 系统管理员 / 未登录 / 伪造 token"""
import json
import threading
import urllib.error
import urllib.request

BASE = "http://localhost/api"
ROWS = []


def login(u):
    req = urllib.request.Request(BASE + "/auth/login",
                                 data=json.dumps({"username": u, "password": "123456"}).encode(),
                                 headers={"Content-Type": "application/json"})
    body = json.loads(urllib.request.urlopen(req).read().decode())
    return body.get("data", {}).get("token") if body.get("data") else None, body.get("message")


def call(token, method, path, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:  # noqa
        return -1, str(e)


def brief(text):
    try:
        o = json.loads(text)
        msg = o.get("message") or ""
        code = o.get("code")
        data = o.get("data")
        if data is None:
            return "code=%s %s" % (code, msg[:70])
        if isinstance(data, dict) and "records" in data:
            return "code=%s 共%d条 total=%s" % (code, len(data["records"]), data.get("total"))
        if isinstance(data, list):
            return "code=%s 数组%d项" % (code, len(data))
        return "code=%s %s" % (code, msg[:50] or str(data)[:60])
    except Exception:
        return text[:90].replace("\n", " ")


def probe(group, name, token, method, path, body=None, expect=""):
    st, text = call(token, method, path, body)
    ROWS.append((group, name, st, brief(text), expect))
    return text


def run():
    u1, _ = login("user1")          # 张明 学生（发布过东西）
    u5, _ = login("user2")          # 李思雨 学生
    u6, _ = login("user3")          # 王浩 学生（item6 发布人）
    pa, _ = login("pointadmin1")    # 周敏 点位管理员（1/3/6）
    pb, _ = login("pointadmin2")    # 吴涛 点位管理员（2/4）
    admin, _ = login("admin")
    banned, bmsg = login("banned1")

    # ---------- 1. 身份与入口 ----------
    probe("身份", "未登录看物品详情", None, "GET", "/found-items/6", expect="401/403")
    probe("身份", "未登录看我的认领", None, "GET", "/claims/my", expect="401/403")
    probe("身份", "伪造 token 看详情", (u1[:-4] + "AAAA"), "GET", "/found-items/6", expect="401/403")
    probe("身份", "封禁账号登录", None, "GET", "/found-items?page=1&size=1", expect="提示已禁用")
    ROWS.append(("身份", "banned1 登录返回", "-", brief(json.dumps({"message": bmsg, "code": "", "data": None})), "应被拒"))
    probe("身份", "学生看管理仪表盘", u1, "GET", "/admin/dashboard", expect="403")
    probe("身份", "点位管理员看管理仪表盘", pa, "GET", "/admin/dashboard", expect="403")
    probe("身份", "点位管理员读别人的盘点", pb, "GET", "/drop-points/1/inventory", expect="403")
    probe("身份", "学生读点位盘点", u1, "GET", "/drop-points/1/inventory", expect="403")

    # ---------- 2. 认领异常 ----------
    probe("认领", "认领自己发布的物品", u6, "POST", "/claims", {"itemId": 6, "answer": "蓝色"}, "400")
    probe("认领", "认领不存在的物品", u1, "POST", "/claims", {"itemId": 999999, "answer": "x"}, "404")
    probe("认领", "认领已归档物品", u1, "POST", "/claims", {"itemId": 9302, "answer": "白色"}, "409")
    probe("认领", "认领丢失件", u1, "POST", "/claims", {"itemId": 20, "answer": "x"}, "409")
    probe("认领", "答案为空", u1, "POST", "/claims", {"itemId": 9301, "answer": ""}, "400")
    probe("认领", "答案 3000 字", u1, "POST", "/claims", {"itemId": 9301, "answer": "蓝" * 3000}, "应限制长度")
    probe("认领", "答案含敏感词", u1, "POST", "/claims", {"itemId": 9301, "answer": "傻逼"}, "400")
    probe("认领", "同一人重复提交(已待审)", u5, "POST", "/claims", {"itemId": 9301, "answer": "蓝色"}, "409")
    probe("认领", "读取别人的申请详情", u1, "GET", "/claims/9302", expect="403")
    probe("认领", "审核别人的申请", u1, "PUT", "/claims/9302/approve", expect="403")
    probe("认领", "审核不存在的申请", admin, "PUT", "/claims/999999/approve", expect="404")
    probe("认领", "对已归档物品的申请点同意", u1, "PUT", "/claims/9301/approve", expect="409")
    probe("认领", "取件缺照片签名", u5, "PUT", "/claims/9302/pickup", {}, "400")
    probe("认领", "对未通过申请直接取件", u5, "PUT", "/claims/9303/pickup",
          {"pickupPhoto": "a.jpg", "pickupSignature": "s.png"}, "409")

    # ---------- 3. 发布/编辑异常 ----------
    probe("发布", "认领中物品重复审核(第二条申请)", u1, "PUT", "/claims/9303/approve", expect="409")
    probe("发布", "作废别人发布的物品", u1, "PUT", "/found-items/6/invalidate", expect="403")
    probe("发布", "归档别人发布的物品", u1, "PUT", "/found-items/6/archive", expect="403")
    probe("发布", "标记他人物品已投放", u1, "PUT", "/found-items/6/mark-placed", expect="403")
    probe("发布", "发布空标题", u1, "POST", "/found-items", {"title": "", "category": "生活用品",
                                                     "foundLocation": "图书馆"}, "400")
    probe("发布", "发布超长标题", u1, "POST", "/found-items", {"title": "水" * 500, "category": "生活用品",
                                                       "foundLocation": "图书馆", "claimQuestion": "q",
                                                       "referenceAnswer": "a"}, "应限制长度")
    probe("发布", "发布时指定他人 founderId", u1, "POST", "/found-items",
          {"title": "【测试】伪造发布人", "category": "生活用品", "foundLocation": "图书馆",
           "claimQuestion": "q", "referenceAnswer": "a", "founderId": 4, "itemStatus": 3}, "忽略越权字段")
    probe("发布", "发布时间设成未来", u1, "POST", "/found-items",
          {"title": "【测试】未来时间", "category": "生活用品", "foundLocation": "图书馆",
           "claimQuestion": "q", "referenceAnswer": "a", "foundTime": "2099-01-01 00:00:00"}, "应校验")

    # ---------- 4. 分页/参数异常 ----------
    probe("参数", "size=100000", u1, "GET", "/found-items?page=1&size=100000", expect="应封顶")
    probe("参数", "page=-1&size=0", u1, "GET", "/found-items?page=-1&size=0", expect="应兜底")
    probe("参数", "page=abc", u1, "GET", "/found-items?page=abc&size=5", expect="400 或兜底")
    probe("参数", "不存在的物品详情", u1, "GET", "/found-items/999999", expect="404")
    probe("参数", "丢失清单非法 state", pa, "GET", "/drop-points/lost/list?state=bogus", expect="兜底")

    # ---------- 5. 并发 ----------
    lock = threading.Lock()
    results = []

    def hammer():
        st, text = call(u5, "POST", "/claims", {"itemId": 9301, "answer": "蓝色again"})
        with lock:
            results.append(brief(text))

    ts = [threading.Thread(target=hammer) for _ in range(5)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    ROWS.append(("并发", "同一人 5 线程同时申请", "-", " | ".join(sorted(set(results))), "只成 1 条"))

    # ---------- 6. 积分口径 ----------
    probe("积分", "学生对别人的工单做积分处置", u1, "PUT", "/disputes/3/credit-apply",
          {"action": "EXECUTE", "note": "x"}, "403")
    probe("积分", "学生创建站点督办", u1, "POST", "/drop-points/lost/21/liability", {"description": "x"}, "403")
    probe("积分", "学生对督办单结案", u1, "PUT", "/drop-points/site-liabilities/1/resolve", {"handleNote": "x"}, "403")
    probe("积分", "点位管理员跑全库对账", pa, "POST", "/admin/claims/reconcile", expect="403")
    probe("积分", "学生跑丢失巡检", u1, "POST", "/admin/lost/sweep", expect="403")

    print("%-6s %-30s %-6s %-46s %s" % ("分组", "场景", "HTTP", "返回", "期望"))
    print("-" * 130)
    for g, n, st, b, e in ROWS:
        print("%-6s %-30s %-6s %-46s %s" % (g, n, st, b, e))


run()
