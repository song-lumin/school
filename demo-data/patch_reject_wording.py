# -*- coding: utf-8 -*-
"""驳回文案与「找回=线下取件」口径对齐（不再说重新公开）"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """            apply.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId()
                    + "）：站点核查确认实物已被他人拿走。若物品找回，站点会重新公开，你可以再次申请。");"""
assert t.count(old) == 1, t.count(old)
new = """            apply.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId()
                    + "）：站点核查确认实物已被他人拿走。物品找回后站点会直接通知你到站领取，不再重开线上认领。");"""
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('reject wording aligned')
