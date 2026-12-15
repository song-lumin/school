# -*- coding: utf-8 -*-
"""补偿发放挪到 alreadyLost 早返回之前，否则「物品早已是丢失」时永远发不出去"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

block = """            // 到站跑空但本人无责：给认领人一笔「跑空补偿 +1」，与「成交才发的认领 +1」分开记账，演示时能分清
            if (apply.getClaimerId() != null) {
                creditService.issueCreditOnce(apply.getClaimerId(), 1, "LOST_VISIT",
                        item.getId(), apply.getId(),
                        "到站找不到实物，非本人责任，跑空补偿 +1（工单#" + dispute.getId() + "）", operatorId);
            }
"""
assert t.count(block) == 1, t.count(block)
t = t.replace(block, '')

anchor = """            if (alreadyLost) {
                // 系统管理员结案（EXECUTE）会再走一遍本分支；状态与申请早已落好，通知在站点提交结论时已发过，不再重复打扰双方
"""
assert t.count(anchor) == 1, t.count(anchor)
t = t.replace(anchor, block + anchor)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('compensation moved before early return')
