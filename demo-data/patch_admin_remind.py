# -*- coding: utf-8 -*-
"""后端：仪表盘加待审核认领/待处理工单计数 + 一键提醒负责人"""
import io

BS = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"


def rw(path, pairs, must_absent=()):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, (path, old[:50], t.count(old))
        t = t.replace(old, new)
    for s in must_absent:
        assert s not in t, (path, s)
    io.open(path, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


# 1) DashboardVO 两个计数
rw(BS + r"\vo\DashboardVO.java", [(
    """    private Long successClaims;\n""",
    """    private Long successClaims;\n    /** 待审核认领申请数（applyStatus=0） */\n    private Long pendingClaims;\n    /** 待处理工单数（未处理 + 处理中） */\n    private Long pendingDisputes;\n""",
)])

# 2) AdminService 接口
rw(BS + r"\service\AdminService.java", [(
    """    DashboardVO getDashboard();\n""",
    """    DashboardVO getDashboard();\n\n    /**\n     * 一键提醒待办责任方：CLAIM=提醒物品发布人审认领，DISPUTE=提醒点位负责人处理工单。\n     * @return 实际收到提醒的人数\n     */\n    int remindPending(String type);\n""",
)])

# 3) AdminServiceImpl：依赖、imports、计数、提醒实现
rw(BS + r"\service\impl\AdminServiceImpl.java", [
    (
        """import com.school.lostfound.entity.CreditLog;\n""",
        """import com.school.lostfound.entity.CreditLog;\nimport com.school.lostfound.entity.Dispute;\nimport com.school.lostfound.entity.DropPoint;\n""",
    ),
    (
        """import com.school.lostfound.mapper.CreditLogMapper;\n""",
        """import com.school.lostfound.mapper.CreditLogMapper;\nimport com.school.lostfound.mapper.DisputeMapper;\nimport com.school.lostfound.mapper.DropPointMapper;\n""",
    ),
    (
        """import com.school.lostfound.service.CreditService;\n""",
        """import com.school.lostfound.service.CreditService;\nimport com.school.lostfound.service.MessageService;\n""",
    ),
    (
        """import java.util.Map;\n""",
        """import java.util.Map;\nimport java.util.Objects;\n""",
    ),
    (
        """    private final CreditService creditService;\n""",
        """    private final CreditService creditService;\n    private final DisputeMapper disputeMapper;\n    private final DropPointMapper dropPointMapper;\n    private final MessageService messageService;\n""",
    ),
    (
        """        dashboard.setSuccessClaims(claimApplyMapper.selectCount(
                new LambdaQueryWrapper<ClaimApply>().eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode())));
""",
        """        dashboard.setSuccessClaims(claimApplyMapper.selectCount(
                new LambdaQueryWrapper<ClaimApply>().eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode())));

        // 待办口径：还没有人处理认领（待审核），以及工单还没出结论（未处理 + 处理中）
        dashboard.setPendingClaims(claimApplyMapper.selectCount(
                new LambdaQueryWrapper<ClaimApply>().eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())));
        dashboard.setPendingDisputes(disputeMapper.selectCount(
                new LambdaQueryWrapper<Dispute>().in(Dispute::getStatus, 0, 3)));
""",
    ),
    (
        """    @Override
    public List<ExpireWarningVO> getExpireWarnings() {\n""",
        """    @Override
    @Transactional
    public int remindPending(String type) {
        if ("CLAIM".equalsIgnoreCase(type)) {
            List<ClaimApply> pending = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                    .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode()));
            if (pending.isEmpty()) {
                return 0;
            }
            List<FoundItem> items = foundItemMapper.selectBatchIds(
                    pending.stream().map(ClaimApply::getItemId).filter(Objects::nonNull).distinct().toList());
            Map<Long, FoundItem> itemById = items.stream()
                    .collect(Collectors.toMap(FoundItem::getId, i -> i));
            Map<Long, List<ClaimApply>> byFounder = pending.stream()
                    .filter(a -> itemById.containsKey(a.getItemId()))
                    .collect(Collectors.groupingBy(a -> itemById.get(a.getItemId()).getFounderId()));

            int sent = 0;
            for (Map.Entry<Long, List<ClaimApply>> e : byFounder.entrySet()) {
                List<ClaimApply> list = e.getValue();
                List<String> titles = list.stream()
                        .map(a -> "《" + itemById.get(a.getItemId()).getTitle() + "》")
                        .distinct().limit(3).toList();
                String titleText = String.join("、", titles) + (list.stream()
                        .map(a -> a.getItemId()).distinct().count() > 3 ? " 等" : "");
                messageService.push(e.getKey(),
                        "有 " + list.size() + " 条认领申请待你审核",
                        "物品" + titleText + " 有人申请认领。请到「我的认领」同意或驳回；超时不处理，失主一直拿不到东西。",
                        "CLAIM_REMIND", list.get(0).getItemId(), list.get(0).getId());
                sent++;
            }
            return sent;
        }

        if ("DISPUTE".equalsIgnoreCase(type)) {
            List<Dispute> pending = disputeMapper.selectList(new LambdaQueryWrapper<Dispute>()
                    .in(Dispute::getStatus, 0, 3));
            if (pending.isEmpty()) {
                return 0;
            }
            List<Long> itemIds = pending.stream().map(Dispute::getItemId)
                    .filter(Objects::nonNull).distinct().toList();
            if (itemIds.isEmpty()) {
                return 0;
            }
            Map<Long, FoundItem> itemById = foundItemMapper.selectBatchIds(itemIds).stream()
                    .collect(Collectors.toMap(FoundItem::getId, i -> i));
            Map<Long, List<Dispute>> byPoint = pending.stream()
                    .filter(d -> d.getItemId() != null && itemById.containsKey(d.getItemId())
                            && itemById.get(d.getItemId()).getDropPointId() != null)
                    .collect(Collectors.groupingBy(d -> itemById.get(d.getItemId()).getDropPointId()));

            int sent = 0;
            for (Map.Entry<Long, List<Dispute>> e : byPoint.entrySet()) {
                DropPoint point = dropPointMapper.selectById(e.getKey());
                if (point == null || point.getAdminId() == null) {
                    continue;
                }
                List<Dispute> list = e.getValue();
                messageService.push(point.getAdminId(),
                        "有 " + list.size() + " 条工单等你现场核验",
                        "站点「" + point.getName() + "」有 " + list.size()
                        + " 条待处理工单（"
                        + list.stream().map(d -> "#" + d.getId()).limit(5).collect(Collectors.joining("、"))
                        + "）。请到「点位工作台 · 纠纷核验」回填现场核验并给出结论。",
                        "DISPUTE_REMIND", list.get(0).getItemId(), null);
                sent++;
            }
            return sent;
        }

        throw new BusinessException(400, "无法识别的提醒类型");
    }

    @Override
    public List<ExpireWarningVO> getExpireWarnings() {\n""",
    ),
])

# 4) Controller 端点
rw(BS + r"\controller\AdminController.java", [(
    """    @GetMapping("/expire-warnings")\n""",
    """    /** 一键提醒待办：type=CLAIM 提醒物品发布人审认领，type=DISPUTE 提醒点位负责人处理工单 */
    @PostMapping("/remind-pending")
    public Result<Integer> remindPending(@RequestParam String type) {
        int sent = adminService.remindPending(type);
        return Result.success(sent == 0 ? "当前没有待办，无需提醒" : "已提醒 " + sent + " 人", sent);
    }

    @GetMapping("/expire-warnings")\n""",
)])

print('backend remind OK')
