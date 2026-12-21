# -*- coding: utf-8 -*-
import json
import urllib.request

for item_id in (6, 207, 7):
    r = urllib.request.Request("http://localhost/api/found-items/%d" % item_id)
    body = json.loads(urllib.request.urlopen(r).read().decode())["data"]
    keep = {k: v for k, v in body.items() if any(s in k.lower() for s in
            ("phone", "contact", "point", "locker", "founder", "admin", "user", "code", "realName"))}
    print("item", item_id, "->", json.dumps(keep, ensure_ascii=False)[:400])
