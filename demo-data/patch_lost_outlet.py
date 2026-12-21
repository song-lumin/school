# -*- coding: utf-8 -*-
"""丢失待查(8)闭环：后端三处改动
1) DropPointServiceImpl 新增 lostRecovered / lostConfirmed
2) DropPointController 新增两个端点
3) DisputeServiceImpl NF_STOLEN 分支关闭认领申请
"""
import io, sys

BASE = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"

def patch(path, old, new):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    norm = raw.replace('\r\n', '\n')
    n = norm.count(old)
    assert n == 1, 'anchor count=%d in %s' % (n, path)
    norm = norm.replace(old, new)
    out = norm.replace('\n', '\r\n') if crlf else norm
    io.open(path, 'w', encoding='utf-8', newline='').write(out)
    print('OK', path.split('\\')[-1], 'crlf=', crlf)

# ---------- 1. DropPointServiceImpl ----------
impl_path = BASE + r"\service\impl\DropPointServiceImpl.java"
impl_old = '''        return "PUBLIC";
    }

    @Override
    public List<InventoryItemVO> getInventory(Long dropPointId) {'''
impl_new = '''        return "PUBLIC";
    }

    @Override
    @Transactional
    public String lostRecovered(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        FoundItem item = getLostItemAtPoint(dropPointId, itemId);

        com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem> updateWrapper =
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<>();
        updateWrapper.eq(FoundItem::getId, itemId)
                .set(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())
                .set(FoundItem::getClaimedAt, null)
                // 找回后从头计时：不重置的话，丢失前已超期的件一公开就会被超期任务收走
                .set(FoundItem::getPublishedAt, LocalDateTime.now())
                .set(FoundItem::getExpireWarningSent, 0);
        foundItemMapper.update(null, updateWrapper);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        messageService.push(publisherId, "丢失件已找回 · 重新公开待认领",
                "此前判为「丢失待查」的物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                        + "」找回并重新公开待认领，公开时间已重新计时。物品归属仍为你。",
                "RETURN", item.getId(), null);

        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已找回 · 可重新申请",
                    "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                            + "」找回并重新公开。你此前那次认领因物品丢失已终止，现在可以重新提交认领申请。",
                    "RETURN", item.getId(), lastApply.getId());
        }
        log.info("丢失件找回重新公开：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "PUBLIC";
    }

    @Override
    @Transactional
    public String lostConfirmed(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        FoundItem item = getLostItemAtPoint(dropPointId, itemId);

        com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem> updateWrapper =
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<>();
        updateWrapper.eq(FoundItem::getId, itemId)
                .set(FoundItem::getItemStatus, ItemStatus.ARCHIVED.getCode())
                .set(FoundItem::getTakedownReason, "丢失待查已确认：实物未能找回，归档结束")
                .set(FoundItem::getTakedownAt, LocalDateTime.now())
                .set(FoundItem::getTakedownBy, operatorId);
        foundItemMapper.update(null, updateWrapper);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        messageService.push(publisherId, "丢失件已确认丢失 · 归档结束",
                "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                        + "」核查确认未能找回，已归档结束，不再公开待认领。该件此前已认定非你责任，诚信分不受影响。",
                "RETURN", item.getId(), null);

        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已确认丢失 · 本单结束",
                    "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                            + "」核查确认未能找回，已归档结束。你此次认领已终止，不影响你的诚信分；若后续有人送回，站点会另行通知。",
                    "RETURN", item.getId(), lastApply.getId());
        }
        log.info("丢失件确认丢失归档：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "ARCHIVED";
    }

    /** 校验物品属于该站点且当前状态确实是「丢失待查」 */
    private FoundItem getLostItemAtPoint(Long dropPointId, Long itemId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }
        if (!item.getItemStatus().equals(ItemStatus.LOST.getCode())) {
            throw new BusinessException(409, "只有「丢失待查」的物品需要这样收尾");
        }
        return item;
    }

    /** 该物品最近一条认领申请（把「找到 / 确认丢失」的结果通知到当事人） */
    private ClaimApply latestApplyOfItem(Long itemId) {
        return claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .orderByDesc(ClaimApply::getId)
                .last("LIMIT 1"));
    }

    @Override
    public List<InventoryItemVO> getInventory(Long dropPointId) {'''

# ---------- 2. DropPointController ----------
ctl_path = BASE + r"\controller\DropPointController.java"
ctl_old = '''        return Result.success("已确认归还入库，物品重新公开待认领", outcome);
    }

    @GetMapping("/{id}/inventory")'''
ctl_new = '''        return Result.success("已确认归还入库，物品重新公开待认领", outcome);
    }

    @PutMapping("/{id}/items/{itemId}/lost-recovered")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostRecovered(@PathVariable Long id,
                                        @PathVariable Long itemId,
                                        Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostRecovered(id, itemId, userId);
        return Result.success("已标记为已找回：物品重新公开待认领，公开时间重新计时", outcome);
    }

    @PutMapping("/{id}/items/{itemId}/lost-confirm")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostConfirmed(@PathVariable Long id,
                                        @PathVariable Long itemId,
                                        Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostConfirmed(id, itemId, userId);
        return Result.success("已确认丢失：物品归档结束，这一单到此终止", outcome);
    }

    @GetMapping("/{id}/inventory")'''

# ---------- 3. DisputeServiceImpl：NF_STOLEN 关申请 ----------
dis_path = BASE + r"\service\impl\DisputeServiceImpl.java"
dis_old = '''        if (RESULT_STOLEN.equals(outcome)) {
            // 被他人拿走：发布人已正常投放，无责；物品挂起待查，认领人保留资格
            item.setItemStatus(ItemStatus.LOST.getCode());
            foundItemMapper.updateById(item);
            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",
                    "你申报的「找不到物品」（工单#" + dispute.getId() + "）经核查：物品「" + item.getTitle()
                            + "」在站点已被他人拿走。物品已转「丢失待查」，发布人不担责，你的取件资格予以保留，请等待站点进一步处理。",
                    "DISPUTE", item.getId(), apply.getId());
            log.info("找不到物品核查：实物被他人拿走，物品转丢失待查。disputeId={}, itemId={}",
                    dispute.getId(), item.getId());
            return;
        }'''
dis_new = '''        if (RESULT_STOLEN.equals(outcome)) {
            // 被他人拿走：发布人已正常投放，无责；物品转「丢失待查」，等站点「已找回（重新公开）」或「确认丢失（归档）」收尾
            item.setItemStatus(ItemStatus.LOST.getCode());
            foundItemMapper.updateById(item);

            // 申请不能停在「待取件」：实物已不在站点，再挂着只会让失主空跑一趟
            apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
            apply.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId()
                    + "）：站点核查确认实物已被他人拿走。若物品找回，站点会重新公开，你可以再次申请。");
            claimApplyMapper.updateById(apply);

            // 同物品其他还没走完的申请一并关闭：去向未明，谁都不能取件
            List<ClaimApply> otherOpen = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                    .eq(ClaimApply::getItemId, item.getId())
                    .ne(ClaimApply::getId, apply.getId())
                    .in(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode(),
                            ClaimStatus.LOCKED.getCode(), ClaimStatus.APPROVED_WAITING_PICKUP.getCode()));
            for (ClaimApply other : otherOpen) {
                other.setApplyStatus(ClaimStatus.REJECTED.getCode());
                other.setRejectReason("物品丢失，本次认领终止（工单#" + dispute.getId() + "）");
                claimApplyMapper.updateById(other);
                messageService.push(other.getClaimerId(), "认领终止 · 物品丢失",
                        "你申请的物品「" + item.getTitle() + "」经站点核查已被他人拿走，本次认领终止。若物品找回并重新公开，你可以再次申请。",
                        "DISPUTE", item.getId(), other.getId());
            }

            messageService.push(apply.getClaimerId(), "取件核查 · 实物已被他人拿走",
                    "你申报的「找不到物品」（工单#" + dispute.getId() + "）经核查：物品「" + item.getTitle()
                            + "」在站点已被他人拿走。物品已转「丢失待查」，发布人不担责；本次认领已终止，"
                            + "站点找回后会把物品重新公开，届时你可以再次申请。若确认找不回，站点会归档结束，不影响你的诚信分。",
                    "DISPUTE", item.getId(), apply.getId());
            Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
            if (publisherId != null) {
                messageService.push(publisherId, "取件核查 · 物品在站被他人拿走",
                        "你招领的物品「" + item.getTitle() + "」经站点核查，在站点已被他人拿走，已转「丢失待查」。"
                                + "你已正常投放实物，本单不认定你的责任；站点会继续调取监控并留意是否有人送回，找回后重新公开，确认找不回则归档结束。",
                        "DISPUTE", item.getId(), null);
            }
            log.info("找不到物品核查：实物被他人拿走，物品转丢失待查、认领申请已关闭。disputeId={}, itemId={}",
                    dispute.getId(), item.getId());
            return;
        }'''

patch(impl_path, impl_old, impl_new)
patch(ctl_path, ctl_old, ctl_new)
patch(dis_path, dis_old, dis_new)
print('ALL DONE')
