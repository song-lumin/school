# -*- coding: utf-8 -*-
"""丢失（实物被他人拿走）：认领人到站跑空但没有责任，补一笔「跑空补偿 +1」，并统一文案"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",
                    "你申报的「找不到物品」（工单#" + dispute.getId() + "）经核查：物品「" + item.getTitle()
                            + "」在站点已被他人拿走。物品已转「丢失待查」，发布人不担责；本次认领已终止，"
                            + "站点找回后会把物品重新公开，届时你可以再次申请。若确认找不回，站点会归档结束，不影响你的诚信分。",
                    "DISPUTE", item.getId(), apply.getId());
"""
assert t.count(old) == 1, t.count(old)
new = """            // 到站跑空但本人无责：给认领人一笔「跑空补偿 +1」，与「成交才发的认领 +1」分开记账，演示时能分清
            if (apply.getClaimerId() != null) {
                creditService.issueCreditOnce(apply.getClaimerId(), 1, "LOST_VISIT",
                        item.getId(), apply.getId(),
                        "到站找不到实物，非本人责任，跑空补偿 +1（工单#" + dispute.getId() + "）", operatorId);
            }
            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",
                    "你申报的「找不到物品」（工单#" + dispute.getId() + "）经核查：物品「" + item.getTitle()
                            + "」在站点已被他人拿走。本次认领终止，但这不是你的责任——不计驳回次数、不扣诚信分。"
                            + "跑这一趟不是白跑：跑空补偿 +1 已计入你的诚信分。物品找回后站点会直接通知你到站领取。",
                    "DISPUTE", item.getId(), apply.getId());
"""
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('lost visit compensation ok')

# 前端积分流水标签
p2 = r"D:\codex\codex-data\schoollose\frontend\src\views\CertificateView.vue"
raw, crlf = io.open(p2, encoding='utf-8', newline='').read(), '\r\n' in io.open(p2, encoding='utf-8', newline='').read()
t = raw.replace('\r\n', '\n')
old2 = """  FORWARD_REWARD: '转发推荐',
"""
assert t.count(old2) == 1, ('cert', t.count(old2))
new2 = """  FORWARD_REWARD: '转发推荐',
  LOST_VISIT: '跑空补偿',
"""
t = t.replace(old2, new2)
io.open(p2, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('cert label ok')
