# -*- coding: utf-8 -*-
"""改造后验收：命中率 / 误命中 / 变体鲁棒性。"""
import json
import urllib.request
import uuid

BASE = "http://localhost/api"
BOUND = "----pyb" + uuid.uuid4().hex
PASS = FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS  %s %s" % (name, extra))
    else:
        FAIL += 1
        print("FAIL  %s %s" % (name, extra))


def login(u="user1", p="123456"):
    req = urllib.request.Request(BASE + "/auth/login", data=json.dumps({"username": u, "password": p}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())["data"]["token"]


TOKEN = login()


def upload(path):
    data = open(path, "rb").read()
    body = b"".join([
        ("--" + BOUND + "\r\nContent-Disposition: form-data; name=\"image\"; filename=\"q.jpg\"\r\n"
         "Content-Type: image/jpeg\r\n\r\n").encode(),
        data,
        ("\r\n--" + BOUND + "--\r\n").encode(),
    ])
    req = urllib.request.Request(BASE + "/lost-notices/search-by-image", data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + BOUND)
    req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode())["data"] or []


D = r"D:\codex\codex-data\schoollose\demo-data" + "\\"

r = upload(D + "tmp-real-umbrella.jpg")
check("雨伞实拍：只命中自己", len(r) == 1 and r[0]["item"]["id"] == 1,
      "返回 %d 条；距离 %s" % (len(r), [x["distance"] for x in r]))

r = upload(D + "tmp-q-earphone.jpg")
ids = [x["item"]["id"] for x in r]
check("耳机盒实拍：命中 208/2 且不含无关件", set(ids) <= {208, 2} and 208 in ids,
      "返回 %s" % ids)
check("结果带真实距离位数字段", all("distance" in x for x in r))

r = upload(D + "tmp-q-white.png")
check("纯白图：返回 0 条", len(r) == 0, "返回 %d 条" % len(r))

r = upload(D + "tmp-q-gray.png")
check("灰白渐变：返回 0 条", len(r) == 0, "返回 %d 条" % len(r))

r = upload(D + "tmp-q-earphone-small.png")
check("缩到 40%：仍能命中耳机盒", 208 in [x["item"]["id"] for x in r],
      "返回 %s" % [(x["item"]["id"], x["distance"]) for x in r])

r = upload(D + "tmp-q-earphone-pad.png")
check("四周加白边：仍能命中耳机盒", 208 in [x["item"]["id"] for x in r],
      "返回 %s" % [(x["item"]["id"], x["distance"]) for x in r])

# 分类过滤仍然生效
r = upload(D + "tmp-q-earphone.jpg")
print("---- 无分类过滤时：%s" % [(x["item"]["id"], x["distance"]) for x in r])

print("\n%d PASS / %d FAIL" % (PASS, FAIL))