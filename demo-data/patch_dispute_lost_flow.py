# -*- coding: utf-8 -*-
"""后端：站点判丢失即下架进丢失管理；系统驳回则该件回归公开池"""
import io

p = (r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"
     r"\service\impl\DisputeServiceImpl.java")
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 站点提交「丢失」结论时立刻下架
old1 = """        dispute.setStatus(STATUS_CREDIT_PENDING);
        disputeMapper.updateById(dispute);
"""
new1 = """        // 站点已判「丢失」：实物确实不在架上，先下架进丢失管理，别再挂在公开池里误导人；
        // 之后系统管理员确认结案，或站点找到后标记「已找回」重新公开。
        if ("LOST".equals(dispute.getSiteDispose())) {
            markItemLost(dispute.getItemId());
        }

        dispute.setStatus(STATUS_CREDIT_PENDING);
        disputeMapper.updateById(dispute);
"""
assert t.count(old1) == 1
t = t.replace(old1, new1)

# 2) 系统驳回：物品必须回归公开池
old2 = """        } else {
            dispute.setStatus(STATUS_REJECTED);
        }
"""
new2 = """        } else {
            dispute.setStatus(STATUS_REJECTED);
            // 驳回站点「丢失」结论：不把物品放回去，它就永远卡在丢失管理里没人收尾
            restoreItemFromLost(dispute, operatorId);
        }
"""
assert t.count(old2) == 1
t = t.replace(old2, new2)

# 3) 两个私有方法，插在 handleInternal 之前
anchor = """    /**
     * 定责执行体，管理员定责与站点现场结案共用同一套状态/积分处理。"""
helpers = """    /** 判为丢失：状态置 8 并记下进丢失管理的时间（已有时间不覆盖） */
    private void markItemLost(Long itemId) {
        if (itemId == null) {
            return;
        }
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null || (item.getItemStatus() != null
                && item.getItemStatus().equals(ItemStatus.LOST.getCode()))) {
            return;
        }
        item.setItemStatus(ItemStatus.LOST.getCode());
        if (item.getLostAt() == null) {
            item.setLostAt(LocalDateTime.now());
        }
        item.setClaimedAt(null);
        foundItemMapper.updateById(item);
    }

    /** 驳回丢失结论：物品回到公开待认领，清掉丢失管理的时间戳，并叫站点把实物重新上架 */
    private void restoreItemFromLost(Dispute dispute, Long operatorId) {
        if (!"LOST".equals(dispute.getSiteDispose()) || dispute.getItemId() == null) {
            return;
        }
        FoundItem item = foundItemMapper.selectById(dispute.getItemId());
        if (item == null || item.getItemStatus() == null
                || !item.getItemStatus().equals(ItemStatus.LOST.getCode())) {
            return;
        }
        foundItemMapper.update(null, new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                .eq(FoundItem::getId, item.getId())
                .set(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())
                .set(FoundItem::getLostAt, null)
                .set(FoundItem::getLostRecoveredAt, null)
                .set(FoundItem::getClaimedAt, null)
                .set(FoundItem::getPublishedAt, LocalDateTime.now())
                .set(FoundItem::getExpireWarningSent, 0));

        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(), "丢失结论已被驳回 · 请重新上架（工单#" + dispute.getId() + "）",
                    "系统管理员认为「" + item.getTitle() + "」并未丢失，已把它从丢失管理恢复到公开待认领。"
                            + "请核对实物后重新上架；若确有丢失证据，请在工单下补充说明后重新提交。",
                    "DISPUTE", item.getId(), dispute.getApplyId());
        }
        log.info("丢失结论被驳回，物品回归公开池：disputeId={}, itemId={}, operator={}",
                dispute.getId(), item.getId(), operatorId);
    }

"""
assert t.count(anchor) == 1
t = t.replace(anchor, helpers + anchor)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
