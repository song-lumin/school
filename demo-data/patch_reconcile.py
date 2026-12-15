# -*- coding: utf-8 -*-
"""补一个兜底对账：物品已作废/归档/超期，认领单却还在等 → 自动终止并通知"""
import io
import sys

ROOT = r"D:\codex\codex-data\schoollose"


def patch(rel, pairs):
    p = ROOT + "\\" + rel
    raw = io.open(p, "r", encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for tag, old, new in pairs:
        if text.count(old) != 1:
            print("FAIL %s / %s count=%d" % (rel, tag, text.count(old)))
            sys.exit(1)
        text = text.replace(old, new)
        print("OK %s / %s" % (rel, tag))
    io.open(p, "w", encoding="utf-8", newline="").write(
        text.replace("\n", "\r\n") if crlf else text)


patch(r"backend\src\main\java\com\school\lostfound\service\ClaimService.java", [
    ("iface",
     "    int releaseStalePickups(int days);",
     """    int releaseStalePickups(int days);

    /**
     * 兜底对账：物品已经作废/归档/超期，或者待取件的物品已经转给别人，
     * 这些认领单永远不会再有结果 —— 统一置为已拒绝并通知本人（不扣分）。
     */
    int reconcileClosedItemApplies();"""),
])

patch(r"backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java", [
    ("impl",
     "    @Override\n    @Transactional\n    public void cancelPickup(Long id, Long currentUserId) {",
     """    @Override
    @Transactional
    public int reconcileClosedItemApplies() {
        List<ClaimApply> open = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .in(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode(),
                        ClaimStatus.LOCKED.getCode(), ClaimStatus.APPROVED_WAITING_PICKUP.getCode()));
        int closed = 0;
        for (ClaimApply a : open) {
            FoundItem item = foundItemMapper.selectById(a.getItemId());
            if (item == null || item.getItemStatus() == null) {
                continue;
            }
            int st = item.getItemStatus();
            boolean itemClosed = st == ItemStatus.VOIDED.getCode()
                    || st == ItemStatus.ARCHIVED.getCode()
                    || st == ItemStatus.EXPIRED.getCode();
            // 待取件还有一条死路：物品已经不在这条申请的「认领中」状态上（给了别人 / 又判丢）
            boolean pickupDead = a.getApplyStatus().equals(ClaimStatus.APPROVED_WAITING_PICKUP.getCode())
                    && st != ItemStatus.CLAIMING.getCode();
            if (!itemClosed && !pickupDead) {
                continue;
            }
            a.setApplyStatus(ClaimStatus.REJECTED.getCode());
            a.setRejectReason(itemClosed
                    ? "物品已下架/归档，本次认领自动终止（不扣诚信分）"
                    : "物品状态已变化，本次待取件自动终止（不扣诚信分）");
            claimApplyMapper.updateById(a);
            if (a.getClaimerId() != null) {
                messageService.push(a.getClaimerId(), "认领已自动终止 · 物品状态变了",
                        "「" + item.getTitle() + "」已经下架或转为其他状态，这条申请不会再等下去，已自动终止，不扣诚信分。"
                                + "如果东西还在，可以重新提交申请。",
                        "CLAIM", item.getId(), a.getId());
            }
            closed++;
        }
        return closed;
    }

    @Override
    @Transactional
    public void cancelPickup(Long id, Long currentUserId) {"""),
])

patch(r"backend\src\main\java\com\school\lostfound\schedule\AutoExpireTask.java", [
    ("task",
     "    /** 待取件超期释放",
     """    /** 兜底对账：物品下架/归档后，挂在它上面的认领单调成「已拒绝」，别让人一直等 */
    @Scheduled(cron = "0 35 3 * * ?")
    @Transactional
    public void autoReconcileClaimApplies() {
        int closed = claimService.reconcileClosedItemApplies();
        if (closed > 0) {
            log.info("兜底终止认领单 {} 笔（物品已下架/状态变化）", closed);
        }
    }

    /** 待取件超期释放"""),
])

patch(r"backend\src\main\java\com\school\lostfound\controller\AdminController.java", [
    ("endpoint",
     "    /** 手动释放超期未取件",
     """    /** 手动跑一次认领单兜底对账：物品已下架还挂着的申请，一次清干净 */
    @PostMapping("/claims/reconcile")
    public Result<Integer> reconcileClaims() {
        int n = claimService.reconcileClosedItemApplies();
        return Result.success(n == 0 ? "没有需要终止的申请" : "已终止 " + n + " 笔并通知本人", n);
    }

    /** 手动释放超期未取件"""),
])

print("DONE")
