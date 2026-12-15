# -*- coding: utf-8 -*-
"""结案（EXECUTE）会再走一遍 NF_STOLEN 分支，重复推送核查通知 —— 已推送过就跳过"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
norm = raw.replace('\r\n', '\n')


def rep(old, new):
    global norm
    assert norm.count(old) == 1, norm.count(old)
    norm = norm.replace(old, new)


rep('''            // 被他人拿走：发布人已正常投放，无责；物品转「丢失待查」，等站点「已找回（重新公开）」或「确认丢失（归档）」收尾
            item.setItemStatus(ItemStatus.LOST.getCode());''',
'''            // 被他人拿走：发布人已正常投放，无责；物品转「丢失待查」，等站点「已找回（重新公开）」或「确认丢失（归档）」收尾
            boolean alreadyLost = item.getItemStatus() != null && item.getItemStatus().equals(ItemStatus.LOST.getCode());
            item.setItemStatus(ItemStatus.LOST.getCode());''')

rep('''            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",''',
'''            if (alreadyLost) {
                // 系统管理员结案（EXECUTE）会再走一遍本分支；状态与申请早已落好，通知在站点提交结论时已发过，不再重复打扰双方
                log.info("找不到物品核查：物品已是丢失待查，只关申请、不重复通知。disputeId={}", dispute.getId());
                return;
            }

            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",''')

io.open(p, 'w', encoding='utf-8', newline='').write(norm.replace('\n', '\r\n') if crlf else norm)
print('OK DisputeServiceImpl crlf=', crlf)
