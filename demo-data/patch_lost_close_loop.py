# -*- coding: utf-8 -*-
"""丢失件收尾闭环：失主已取走 / 3 天催办 / 30 天自动归档 / 通知全体被终止申请人 / 一件只结算一次"""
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
    out = text.replace("\n", "\r\n") if crlf else text
    io.open(p, "w", encoding="utf-8", newline="").write(out)


# ============ 1. 实体 + VO ============
patch(r"backend\src\main\java\com\school\lostfound\entity\FoundItem.java", [
    ("fields",
     """    /** 找回时间：非空即「已找回」，与物品当前状态无关（可能已重新公开或又被领取） */
    private LocalDateTime lostRecoveredAt;""",
     """    /** 找回时间：非空即「已找回」，与物品当前状态无关（可能已重新公开或又被领取） */
    private LocalDateTime lostRecoveredAt;

    /** 失主已取走时间：找回之后的最后一步，线下签字交付才算结束 */
    private LocalDateTime takenAt;

    /** 取走登记经办人（点位负责人或系统管理员） */
    private Long takenBy;

    /** 判丢满 3 天催办时间：非空表示已提醒过站点，不重复打扰 */
    private LocalDateTime lostRemindAt;

    /** 系统自动归档时间（满 30 天 / 取走后 7 天） */
    private LocalDateTime autoArchivedAt;"""),
])

patch(r"backend\src\main\java\com\school\lostfound\vo\LostItemVO.java", [
    ("fields",
     """    private LocalDateTime lostRecoveredAt;""",
     """    private LocalDateTime lostRecoveredAt;
    /** 失主已取走时间，非空即「已取走」 */
    private LocalDateTime takenAt;
    /** 3 天催办时间，非空表示站点已被提醒过 */
    private LocalDateTime lostRemindAt;
    /** 系统自动归档时间 */
    private LocalDateTime autoArchivedAt;"""),
])

# ============ 2. 积分：新增「是否已拿过某类分」 ============
patch(r"backend\src\main\java\com\school\lostfound\service\CreditService.java", [
    ("iface",
     "    boolean hasLivePickupReward(Long userId, Long itemId);",
     """    boolean hasLivePickupReward(Long userId, Long itemId);

    /**
     * 该用户在这件物品上是否已经拿过某一类型的分（如跑空补偿 LOST_VISIT）。
     * 用于「一个申请只结算一次」：跑空补偿发过，找回后再取件就不再发认领 +1。
     */
    boolean hasCredit(Long userId, Long itemId, String operationType);"""),
])

patch(r"backend\src\main\java\com\school\lostfound\service\impl\CreditServiceImpl.java", [
    ("impl",
     "    private final MessageService messageService;",
     """    @Override
    public boolean hasCredit(Long userId, Long itemId, String operationType) {
        if (userId == null || itemId == null || operationType == null) {
            return false;
        }
        Long issued = creditLogMapper.selectCount(new LambdaQueryWrapper<CreditLog>()
                .eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, operationType)
                .eq(CreditLog::getRelatedItemId, itemId));
        if (issued == null || issued == 0) {
            return false;
        }
        Long rolled = creditLogMapper.selectCount(new LambdaQueryWrapper<CreditLog>()
                .eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, "ROLLBACK")
                .eq(CreditLog::getRelatedItemId, itemId));
        return issued - (rolled == null ? 0 : rolled) > 0;
    }

    private final MessageService messageService;"""),
])

# ============ 3. 服务接口 + 控制器 ============
patch(r"backend\src\main\java\com\school\lostfound\service\DropPointService.java", [
    ("iface",
     "    /** 丢失管理清单：state = all / pending(未找回) / recovered(已找回) / closed(已确认丢失归档) */",
     """    /** 失主已取走：找回之后的最后一步，登记时间与经办人，奖励按件只结算一次 */
    String lostTaken(Long itemId, Long operatorId);

    /** 丢失管理清单：state = all / pending(未找回) / recovered(已找回) / closed(已确认丢失归档) */"""),
])

patch(r"backend\src\main\java\com\school\lostfound\controller\DropPointController.java", [
    ("taken",
     """    @GetMapping("/lost/list")""",
     """    /** 失主已取走：找回之后的最后一步，物品仍留在丢失清单，满 7 天自动归档 */
    @PutMapping("/lost/{itemId}/taken")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<String> lostTaken(@PathVariable Long itemId, Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        String outcome = dropPointService.lostTaken(itemId, userId);
        return Result.success("已登记失主取走：奖励按件只结算一次", outcome);
    }

    @GetMapping("/lost/list")"""),
])

# ============ 4. 丢失服务实现 ============
patch(r"backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java", [
    ("recovered-notify",
     """        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已找回 · 请线下联系站点",
                    "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                            + "」找回。你不需要在系统里重新申请，直接联系站点约定时间取回即可。",
                    "RETURN", item.getId(), lastApply.getId());
        }""",
     """        // 因丢失被终止的每一笔申请都要收到结果，不能只通知最近一条
        notifyLossTerminated(item, "丢失件已找回 · 请线下联系站点",
                "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                        + "」找回。你不需要在系统里重新申请，直接联系站点约定时间取回即可。");"""),

    ("confirmed-notify",
     """        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已确认丢失 · 本单结束",
                    "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                            + "」核查确认未能找回，已归档结束。你此次认领已终止，不影响你的诚信分；若后续有人送回，站点会另行通知。",
                    "RETURN", item.getId(), lastApply.getId());
        }""",
     """        notifyLossTerminated(item, "丢失件已确认丢失 · 本单结束",
                "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                        + "」核查确认未能找回，已归档结束。你此次认领已终止，不影响你的诚信分；若后续有人送回，站点会另行通知。");"""),

    ("taken-method",
     "    /** 校验物品属于该站点且当前状态确实是「丢失待查」 */",
     """    @Override
    @Transactional
    public String lostTaken(Long itemId, Long operatorId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!ItemStatus.LOST.getCode().equals(item.getItemStatus())) {
            throw new BusinessException(409, "只有还挂在丢失清单里的物品才需要做取走登记");
        }
        if (item.getLostRecoveredAt() == null) {
            throw new BusinessException(409, "先点「找回」，再登记失主取走");
        }
        if (item.getTakenAt() != null) {
            throw new BusinessException(409, "这件已经登记过取走，无需重复操作");
        }

        User operator = userMapper.selectById(operatorId);
        boolean isSysAdmin = operator != null
                && operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN;
        if (!isSysAdmin) {
            DropPoint point = item.getDropPointId() == null
                    ? null : dropPointMapper.selectById(item.getDropPointId());
            if (point == null || !operatorId.equals(point.getAdminId())) {
                throw new BusinessException(403, "只能登记本站点物品的取走");
            }
        }

        LocalDateTime now = LocalDateTime.now();
        foundItemMapper.update(null,
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                        .eq(FoundItem::getId, itemId)
                        .set(FoundItem::getTakenAt, now)
                        .set(FoundItem::getTakenBy, operatorId));

        Long publisherId = item.getActualFounderId() != null
                ? item.getActualFounderId() : item.getFounderId();
        // 拾获 +3 按「成交」口径结算：同一件只发一笔未回滚的 +3
        if (publisherId != null && !creditService.hasLivePickupReward(publisherId, itemId)) {
            creditService.issueCreditOnce(publisherId, 3, "PICKUP_ISSUE", itemId, null,
                    "丢失件找回并交给失主（拾获者）", operatorId);
        }

        // 认领 +1 只给「没拿过跑空补偿」的那位：一条申请只结算一次，不能既拿补偿又拿成交分
        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            boolean compensated = creditService.hasCredit(lastApply.getClaimerId(), itemId, "LOST_VISIT");
            boolean proxyReviewed = lastApply.getReviewedByAdmin() != null
                    && lastApply.getReviewedByAdmin() == 1;
            if (!compensated && !proxyReviewed) {
                creditService.issueCreditOnce(lastApply.getClaimerId(), 1, "PICKUP_ISSUE",
                        itemId, lastApply.getId(), "丢失件找回后取回（认领者）", operatorId);
            }
            messageService.push(lastApply.getClaimerId(), "物品已取走 · 这一单结束",
                    "「" + item.getTitle() + "」已由站点确认交付，取走时间与经办人已记账。"
                            + (compensated
                            ? "你此前已收到跑空补偿 +1，按「一件只结算一次」不再重复发分。"
                            : "本次认领 +1 已计入你的诚信分。"),
                    "RETURN", item.getId(), lastApply.getId());
        }

        if (publisherId != null && !publisherId.equals(operatorId)) {
            messageService.push(publisherId, "丢失件已交付失主 · 拾获奖励已结算",
                    "「" + item.getTitle() + "」已由站点确认交给失主，取走时间与经办人已记账，这一单到此结束。"
                            + "拾获奖励 +3 按「一件只结算一次」发放，不重复计分。",
                    "RETURN", item.getId(), null);
        }
        log.info("丢失件取走登记：itemId={}, operator={}", itemId, operatorId);
        return "TAKEN";
    }

    /** 因「丢失」被终止的申请（驳回原因里带物品丢失）：结果要通知到每一位申请人 */
    private void notifyLossTerminated(FoundItem item, String title, String content) {
        List<ClaimApply> terminated = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失"));
        for (ClaimApply a : terminated) {
            if (a.getClaimerId() == null) {
                continue;
            }
            messageService.push(a.getClaimerId(), title, content, "RETURN", item.getId(), a.getId());
        }
    }

    /** 校验物品属于该站点且当前状态确实是「丢失待查」 */"""),

    ("vo-fields",
     "            vo.setTakedownReason(item.getTakedownReason());",
     """            vo.setTakedownReason(item.getTakedownReason());
            vo.setTakenAt(item.getTakenAt());
            vo.setLostRemindAt(item.getLostRemindAt());
            vo.setAutoArchivedAt(item.getAutoArchivedAt());"""),
])

# ============ 5. 定时任务：生命周期巡检 ============
patch(r"backend\src\main\java\com\school\lostfound\schedule\AutoExpireTask.java", [
    ("inject",
     "    private final FoundItemMapper foundItemMapper;",
     "    private final FoundItemMapper foundItemMapper;\n    private final LostLifecycleService lostLifecycleService;"),

    ("import",
     "import com.school.lostfound.mapper.FoundItemMapper;",
     "import com.school.lostfound.mapper.FoundItemMapper;\nimport com.school.lostfound.service.LostLifecycleService;"),

    ("task",
     "    @Scheduled(cron = \"0 30 3 * * ?\")",
     """    /** 丢失件收尾巡检：满 3 天催站点、满 30 天无未结工单自动归档、取走后 7 天归档 */
    @Scheduled(cron = "0 40 3 * * ?")
    @Transactional
    public void autoSweepLost() {
        log.info("丢失件生命周期巡检：{}", lostLifecycleService.sweep());
    }

    @Scheduled(cron = "0 30 3 * * ?")"""),
])

# ============ 6. 管理端手动跑一次巡检（演示 / 补跑） ============
patch(r"backend\src\main\java\com\school\lostfound\controller\AdminController.java", [
    ("sweep",
     """    @GetMapping("/expire-warnings")""",
     """    /** 手动跑一次丢失件巡检：3 天催办 / 30 天归档 / 取走后 7 天归档，返回处理条数 */
    @PostMapping("/lost/sweep")
    public Result<java.util.Map<String, Object>> sweepLost() {
        java.util.Map<String, Object> r = lostLifecycleService.sweep();
        return Result.success("巡检完成", r);
    }

    @GetMapping("/expire-warnings")"""),

    ("field",
     "    private final AdminService adminService;",
     "    private final AdminService adminService;\n    private final LostLifecycleService lostLifecycleService;"),

    ("import",
     "import com.school.lostfound.service.AdminService;",
     "import com.school.lostfound.service.AdminService;\nimport com.school.lostfound.service.LostLifecycleService;"),
])

print("BACKEND DONE")
