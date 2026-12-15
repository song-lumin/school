# -*- coding: utf-8 -*-
import json
import urllib.error
import urllib.request

BASE = "http://localhost/api"

cases = [
    ("随机假 token", "abc.def.ghi", "GET", "/claims/my"),
    ("空 Bearer", "", "GET", "/claims/my"),
    ("签名被改", None, "GET", "/claims/my"),
]
req = urllib.request.Request(BASE + "/auth/login",
                             data=json.dumps({"username": "user1", "password": "123456"}).encode(),
                             headers={"Content-Type": "application/json"})
tok = json.loads(urllib.request.urlopen(req).read().decode())["data"]["token"]
parts = tok.split(".")
tampered = parts[0] + "." + parts[1] + "." + ("A" * len(parts[2]))
tail = tok[:-4] + "AAAA"

for name, t, method, path in cases:
    if t is None:
        t = tampered
    else:
        t = t
    r = urllib.request.Request(BASE + path, method=method)
    if t:
        r.add_header("Authorization", "Bearer " + t)
    try:
        resp = urllib.request.urlopen(r)
        print("%-12s HTTP %s %s" % (name, resp.status, resp.read().decode()[:60]))
    except urllib.error.HTTPError as e:
        print("%-12s HTTP %s %s" % (name, e.code, e.read().decode()[:60]))

r = urllib.request.Request(BASE + "/claims/my")
r.add_header("Authorization", "Bearer " + tail)
try:
    resp = urllib.request.urlopen(r)
    print("%-12s HTTP %s %s" % ("改末4位", resp.status, resp.read().decode()[:60]))
except urllib.error.HTTPError as e:
    print("%-12s HTTP %s %s" % ("改末4位", e.code, e.read().decode()[:60]))
