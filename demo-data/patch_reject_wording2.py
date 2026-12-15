# -*- coding: utf-8 -*-
"""另一处「重新公开」文案对齐"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = '"你申请的物品「" + item.getTitle() + "」经站点核查已被他人拿走，本次认领终止。若物品找回并重新公开，你可以再次申请。",'
assert t.count(old) == 1, t.count(old)
new = '"你申请的物品「" + item.getTitle() + "」经站点核查已被他人拿走，本次认领终止。物品找回后站点会直接通知你到站领取。",'
t = t.replace(old, new)

old2 = """                other.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId() + "）");"""
assert t.count(old2) == 1, t.count(old2)
new2 = """                other.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId()
                        + "）：物品找回后站点会直接通知你到站领取，不再重开线上认领。");"""
t = t.replace(old2, new2)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('second wording aligned')
