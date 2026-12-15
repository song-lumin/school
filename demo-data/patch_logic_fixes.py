# -*- coding: utf-8 -*-
"""逻辑漏洞修复：跨点位越权、取走选错人、待取件超期占用"""
import io
import sys

ROOT = r"D:\codex\codex-data\schoollose"


def patch(rel, pairs):
    p = ROOT + "\\" + rel
    raw = io.open(p, "r", encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for tag, old, new in pairs:
        n = text.count(old)
        if n != 1:
            print("FAIL %s / %s count=%d" % (rel, tag, n))
            sys.exit(1)
        text = text.replace(old, new)
        print("OK %s / %s" % (rel, tag))
    io.open(p, "w", encoding="utf-8", newline="").write(
        text.replace("\n", "\r\n") if crlf else text)


# ================= 1. 跨点位越权 =================
patch(r"backend\src\main\java\com\school\lostfound\service\DropPointService.java", [
    ("pending-items", "    List<FoundItem> getPendingItems(Long dropPointId);",
     "    List<FoundItem> getPendingItems(Long dropPointId, Long operatorId);"),
    ("pending-pickups", "    List<ClaimApplyVO> getPendingPickups(Long dropPointId);",
     "    List<ClaimApplyVO> getPendingPickups(Long dropPointId, Long operatorId);"),
    ("inventory", "    List<InventoryItemVO> getInventory(Long dropPointId);",
     "    List<InventoryItemVO> getInventory(Long dropPointId, Long operatorId);"),
])

patch(r"backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java", [
    ("pending-items",
     """    public List<FoundItem> getPendingItems(Long dropPointId) {
        getDropPointOrThrow(dropPointId);""",
     """    public List<FoundItem> getPendingItems(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);"""),

    ("pending-pickups",
     """    public List<ClaimApplyVO> getPendingPickups(Long dropPointId) {
        getDropPointOrThrow(dropPointId);""",
     """    public List<ClaimApplyVO> getPendingPickups(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);"""),

    ("inventory",
     """    public List<InventoryItemVO> getInventory(Long dropPointId) {
        getDropPointOrThrow(dropPointId);""",
     """    public List<InventoryItemVO> getInventory(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);"""),

    ("check",
     """    public void checkItem(Long dropPointId, CheckRequest request, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);""",
     """    public void checkItem(Long dropPointId, CheckRequest request, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);"""),

    ("returnIn",
     """    public String returnIn(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);""",
     """    public String returnIn(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);"""),

    ("lostRecovered",
     """    public String lostRecovered(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);""",
     """    public String lostRecovered(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);"""),

    ("lostConfirmed",
     """    public String lostConfirmed(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);""",
     """    public String lostConfirmed(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);"""),

    ("helper",
     "    private DropPoint getDropPointOrThrow(Long id) {",
     """    /**
     * 点位数据只能由该点位负责人或系统管理员碰：跨点位一律 403。
     * 之前只校验「物品属于该点位」，没校验「你是不是这个点位的负责人」，
     * 导致任何点位管理员都能拿别的点位 id 去核销、找回、甚至确认丢失。
     */
    private void assertPointOperator(Long dropPointId, Long operatorId) {
        User operator = operatorId == null ? null : userMapper.selectById(operatorId);
        if (operator == null) {
            throw new BusinessException(403, "权限不足");
        }
        if (operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN) {
            return;
        }
        DropPoint point = getDropPointOrThrow(dropPointId);
        if (!operatorId.equals(point.getAdminId())) {
            throw new BusinessException(403, "只能操作自己负责的站点");
        }
    }

    private DropPoint getDropPointOrThrow(Long id) {"""),

    ("lostTakenOwner",
     """        // 交付对象只认""",
     """        // 交付对象只认""") if False else ("lostTakenApply",
     """        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            boolean compensated = creditService.hasCredit(lastApply.getClaimerId(), itemId, "LOST_VISIT");""",
     """        // 交付对象只认「因丢失被终止」的那条申请：末尾那条可能只是最近被驳回的路人
        ClaimApply lastApply = lostTerminatedApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            boolean compensated = creditService.hasCredit(lastApply.getClaimerId(), itemId, "LOST_VISIT");"""),

    ("lostTerminatedHelper",
     "    /** 因「丢失」被终止的申请（驳回原因里带物品丢失）：结果要通知到每一位申请人 */",
     """    /** 这件物品上最后一条「因丢失被终止」的申请（交付给谁只认它） */
    private ClaimApply lostTerminatedApplyOfItem(Long itemId) {
        return claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失")
                .orderByDesc(ClaimApply::getId)
                .last("LIMIT 1"));
    }

    /** 因「丢失」被终止的申请（驳回原因里带物品丢失）：结果要通知到每一位申请人 */"""),
])

patch(r"backend\src\main\java\com\school\lostfound\controller\DropPointController.java", [
    ("pending-items",
     """    public Result<List<FoundItem>> getPendingItems(@PathVariable Long id) {
        return Result.success(dropPointService.getPendingItems(id));
    }""",
     """    public Result<List<FoundItem>> getPendingItems(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getPendingItems(id, (Long) authentication.getPrincipal()));
    }"""),

    ("pending-pickups",
     """    public Result<List<ClaimApplyVO>> getPendingPickups(@PathVariable Long id) {
        return Result.success(dropPointService.getPendingPickups(id));
    }""",
     """    public Result<List<ClaimApplyVO>> getPendingPickups(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getPendingPickups(id, (Long) authentication.getPrincipal()));
    }"""),

    ("inventory",
     """    public Result<List<InventoryItemVO>> getInventory(@PathVariable Long id) {
        return Result.success(dropPointService.getInventory(id));
    }""",
     """    public Result<List<InventoryItemVO>> getInventory(@PathVariable Long id, Authentication authentication) {
        return Result.success(dropPointService.getInventory(id, (Long) authentication.getPrincipal()));
    }"""),
])

# ================= 2. 待取件超期释放 =================
patch(r"backend\src\main\java\com\school\lostfound\service\ClaimService.java", [
    ("release",
     "    void cancelPickup(Long id, Long currentUserId);",
     """    void cancelPickup(Long id, Long currentUserId);

    /**
     * 释放超期未取件：通过后 days 天没人到站，申请作废、物品重新公开，不扣分。
     * 否则一件物品会被一条待取件申请永久占住，别人再也认领不了。
     */
    int releaseStalePickups(int days);"""),
])

patch(r"backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java", [
    ("release",
     "    @Override\n    @Transactional\n    public void cancelPickup(Long id, Long currentUserId) {",
     """    @Override
    @Transactional
    public int releaseStalePickups(int days) {
        java.time.LocalDateTime deadline = java.time.LocalDateTime.now().minusDays(days);
        List<ClaimApply> stale = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getApplyStatus, ClaimStatus.APPROVED_WAITING_PICKUP.getCode())
                .lt(ClaimApply::getCreatedAt, deadline));
        int released = 0;
        for (ClaimApply a : stale) {
            FoundItem item = foundItemMapper.selectById(a.getItemId());
            if (item == null || item.getItemStatus() == null) {
                continue;
            }
            // 只释放仍停在「认领中」的：已交付、已丢失、已归档的一律不碰
            if (item.getItemStatus() != ItemStatus.CLAIMING.getCode()) {
                continue;
            }
            a.setApplyStatus(ClaimStatus.REJECTED.getCode());
            a.setRejectReason("超过 " + days + " 天未到站取件，本次认领自动作废，物品已重新公开");
            claimApplyMapper.updateById(a);

            item.setItemStatus(ItemStatus.PUBLIC.getCode());
            item.setClaimedAt(null);
            foundItemMapper.updateById(item);

            if (a.getClaimerId() != null) {
                messageService.push(a.getClaimerId(), "超期未取件 · 本次认领作废",
                        "「" + item.getTitle() + "」审核通过后超过 " + days + " 天没人到站取件，本次认领已自动作废（不扣诚信分）。"
                                + "物品已重新公开，需要的话可以重新提交申请。",
                        "CLAIM", item.getId(), a.getId());
            }
            released++;
        }
        if (released > 0) {
            log.info("超期未取件释放 {} 笔（超过 {} 天）", released, days);
        }
        return released;
    }

    @Override
    @Transactional
    public void cancelPickup(Long id, Long currentUserId) {"""),
])

patch(r"backend\src\main\java\com\school\lostfound\schedule\AutoExpireTask.java", [
    ("claim-field",
     "    private final LostLifecycleService lostLifecycleService;",
     "    private final LostLifecycleService lostLifecycleService;\n    private final ClaimService claimService;"),
    ("claim-import",
     "import com.school.lostfound.service.LostLifecycleService;",
     "import com.school.lostfound.service.ClaimService;\nimport com.school.lostfound.service.LostLifecycleService;"),
    ("claim-task",
     """    /** 丢失件收尾巡检""",
     """    /** 待取件超期释放：通过后 30 天没人来拿，物品重新公开，别让一条申请把物品锁死 */
    @Scheduled(cron = "0 50 3 * * ?")
    @Transactional
    public void autoReleaseStalePickups() {
        int released = claimService.releaseStalePickups(30);
        if (released > 0) {
            log.info("超期未取件自动释放 {} 笔", released);
        }
    }

    /** 丢失件收尾巡检"""),
])

patch(r"backend\src\main\java\com\school\lostfound\controller\AdminController.java", [
    ("claim-field", "    private final LostLifecycleService lostLifecycleService;",
     "    private final LostLifecycleService lostLifecycleService;\n    private final ClaimService claimService;"),
    ("claim-import", "import com.school.lostfound.service.LostLifecycleService;",
     "import com.school.lostfound.service.ClaimService;\nimport com.school.lostfound.service.LostLifecycleService;"),
    ("claim-endpoint",
     "    /** 手动跑一次丢失件巡检",
     """    /** 手动释放超期未取件（默认 30 天）：演示与补跑用 */
    @PostMapping("/pickups/release-stale")
    public Result<Integer> releaseStalePickups(@RequestParam(defaultValue = "30") int days) {
        int n = claimService.releaseStalePickups(days);
        return Result.success(n == 0 ? "没有超期未取件的申请" : "已释放 " + n + " 笔，物品重新公开", n);
    }

    /** 手动跑一次丢失件巡检"""),
])

print("FIX DONE")
