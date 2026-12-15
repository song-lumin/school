# -*- coding: utf-8 -*-
"""申诉工单排序：待你处置的排最前，同组内按提交时间倒序"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = "        wrapper.orderByAsc(Dispute::getStatus).orderByDesc(Dispute::getCreatedAt);"
new = ("        // 排序：需要你处置的排最前（待积分处置 4 → 处理中 3 → 未处理 0 → 已结案通过 1 → 已结案驳回 2），\n"
       "        // 同一组内按提交时间倒序，避免已结案的单把待办挤到后面几页\n"
       "        wrapper.last(\"order by case status when 4 then 0 when 3 then 1 when 0 then 2 when 1 then 3 else 4 end asc, created_at desc\");")
assert t.count(old) == 2, t.count(old)
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('order patched x2')
