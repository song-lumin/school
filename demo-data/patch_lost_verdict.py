# -*- coding: utf-8 -*-
"""丢失清单补 siteVerdict，前端据此判断「一键结案」还是「走积分弹窗」"""
import io, re

vo = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\vo\LostItemVO.java"
raw = io.open(vo, encoding='utf-8', newline='').read()
if 'siteVerdict' not in raw:
    raw = raw.replace("    private Integer disputeStatus;\n",
                      "    private Integer disputeStatus;\n    private String siteVerdict;\n")
    io.open(vo, 'w', encoding='utf-8', newline='').write(raw)
print('vo siteVerdict:', 'siteVerdict' in io.open(vo, encoding='utf-8').read())

impl = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java"
raw = io.open(impl, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
old = """                vo.setDisputeId(d.getId());
                vo.setDisputeStatus(d.getStatus());
"""
assert t.count(old) == 1, t.count(old)
new = """                vo.setDisputeId(d.getId());
                vo.setDisputeStatus(d.getStatus());
                vo.setSiteVerdict(d.getSiteVerdict());
"""
t = t.replace(old, new)
io.open(impl, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('impl patched')
