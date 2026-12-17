package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.school.lostfound.entity.CameraLog;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.CreditLog;
import com.school.lostfound.entity.Dispute;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.HandInLog;
import com.school.lostfound.entity.ReportLog;
import com.school.lostfound.entity.SiteLiability;
import com.school.lostfound.entity.User;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.enums.UserRole;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.CameraLogMapper;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.CreditLogMapper;
import com.school.lostfound.mapper.DisputeMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.HandInLogMapper;
import com.school.lostfound.mapper.ReportLogMapper;
import com.school.lostfound.mapper.SiteLiabilityMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.AdminService;
import com.school.lostfound.service.CreditService;
import com.school.lostfound.service.MessageService;
import com.school.lostfound.service.RiskControlService;
import com.school.lostfound.vo.DashboardVO;
import com.school.lostfound.vo.ExpireWarningVO;
import com.school.lostfound.vo.TodoItemVO;
import com.school.lostfound.vo.UserVO;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.BeanUtils;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class AdminServiceImpl implements AdminService {

    private final UserMapper userMapper;
    private final FoundItemMapper foundItemMapper;
    private final ClaimApplyMapper claimApplyMapper;
    private final CreditLogMapper creditLogMapper;
    private final CreditService creditService;
    private final DisputeMapper disputeMapper;
    private final DropPointMapper dropPointMapper;
    private final ReportLogMapper reportLogMapper;
    private final CameraLogMapper cameraLogMapper;
    private final SiteLiabilityMapper siteLiabilityMapper;
    private final MessageService messageService;
    private final RiskControlService riskControlService;
    private final HandInLogMapper handInLogMapper;

    @Override
    public IPage<UserVO> listUsers(String keyword, String role, Integer status, int page, int size) {
        LambdaQueryWrapper<User> wrapper = new LambdaQueryWrapper<>();

        if (StringUtils.hasText(keyword)) {
            wrapper.and(w -> w.like(User::getUsername, keyword)
                    .or().like(User::getRealName, keyword)
                    .or().like(User::getStudentId, keyword));
        }
        if (StringUtils.hasText(role)) {
            wrapper.eq(User::getRole, UserRole.valueOf(role));
        }
        if (status != null) {
            wrapper.eq(User::getStatus, status);
        }

        wrapper.orderByDesc(User::getCreatedAt);

        IPage<User> result = userMapper.selectPage(new Page<>(page, size), wrapper);

        Page<UserVO> voPage = new Page<>(result.getCurrent(), result.getSize(), result.getTotal());
        voPage.setRecords(result.getRecords().stream()
                .map(this::convertToVO)
                .collect(Collectors.toList()));
        return voPage;
    }

    @Override
    @Transactional
    public void updateUserRole(Long userId, String role) {
        User user = getUserOrThrow(userId);

        UserRole newRole;
        try {
            newRole = UserRole.valueOf(role);
        } catch (IllegalArgumentException e) {
            throw new BusinessException(400, "无效的角色：" + role);
        }

        user.setRole(newRole);
        userMapper.updateById(user);
    }

    @Override
    @Transactional
    public void updateUserStatus(Long userId, Integer status) {
        User user = getUserOrThrow(userId);

        if (status == null || (status != 0 && status != 1)) {
            throw new BusinessException(400, "无效的状态值");
        }

        boolean wasDisabled = user.getStatus() != null && user.getStatus() == 0;
        user.setStatus(status);
        userMapper.updateById(user);

        // 解封时把负分清零：黑名单是「扣到下限」触发的，解封即重新开始；
        // 否则解封后只要再被扣 1 分就立刻又进黑名单，等于解封无效
        int score = user.getCreditScore() == null ? 0 : user.getCreditScore();
        if (status == 1 && wasDisabled && score < 0
                && user.getRole() != UserRole.POINT_ADMIN && user.getRole() != UserRole.SYS_ADMIN) {
            creditService.issueCredit(userId, -score, "ADMIN_RESET", null, null,
                    "管理员解封：诚信积分清零重新计算", null);
        }
    }

    @Override
    public DashboardVO getDashboard() {
        DashboardVO dashboard = new DashboardVO();

        dashboard.setTotalItems(foundItemMapper.selectCount(null));
        dashboard.setPublicItems(foundItemMapper.selectCount(
                new LambdaQueryWrapper<FoundItem>().eq(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())));
        dashboard.setPickedUpItems(foundItemMapper.selectCount(
                new LambdaQueryWrapper<FoundItem>().eq(FoundItem::getItemStatus, ItemStatus.PICKED_UP.getCode())));

        dashboard.setTotalUsers(userMapper.selectCount(null));
        dashboard.setTotalClaims(claimApplyMapper.selectCount(null));
        dashboard.setSuccessClaims(claimApplyMapper.selectCount(
                new LambdaQueryWrapper<ClaimApply>().eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode())));

        // 待办口径：还没有人处理认领（待审核），以及工单还没出结论（未处理 + 处理中）
        dashboard.setPendingClaims(claimApplyMapper.selectCount(
                new LambdaQueryWrapper<ClaimApply>().eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())));
        dashboard.setPendingDisputes(disputeMapper.selectCount(
                new LambdaQueryWrapper<Dispute>().in(Dispute::getStatus, 0, 3)));

        List<FoundItem> items = foundItemMapper.selectList(
                new LambdaQueryWrapper<FoundItem>().select(FoundItem::getCategory));
        Map<String, Long> itemsByCategory = items.stream()
                .collect(Collectors.groupingBy(FoundItem::getCategory, Collectors.counting()));
        dashboard.setItemsByCategory(itemsByCategory);

        // 近 14 日认领提交趋势：按「提交日」计数、不筛状态，口径与图表标题一致
        LocalDateTime fourteenDaysAgo = LocalDateTime.now().minus(14, ChronoUnit.DAYS);
        List<ClaimApply> recentClaims = claimApplyMapper.selectList(
                new LambdaQueryWrapper<ClaimApply>()
                        .ge(ClaimApply::getCreatedAt, fourteenDaysAgo));
        Map<String, Long> claimsByDay = recentClaims.stream()
                .collect(Collectors.groupingBy(
                        c -> c.getCreatedAt().toLocalDate().toString(),
                        Collectors.counting()));
        dashboard.setClaimsByDay(claimsByDay);
        dashboard.setTodos(buildTodos());

        return dashboard;
    }

    /**
     * 工作台待办聚合：把散在 5 个页签里的「需要系统管理员动手的事」收成一排卡。
     * 口径固定在这里，前端只负责展示与跳转，不再各自算一套数字。
     */
    private List<TodoItemVO> buildTodos() {
        LocalDateTime sla24 = LocalDateTime.now().minusHours(24);
        LocalDateTime sla3d = LocalDateTime.now().minusDays(3);
        List<TodoItemVO> todos = new java.util.ArrayList<>();

        // ① 认领待审：审核权在点位，超 24h 系统已自动催；这里只给管理员「再催一次」，不给代审
        long claimPending = claimApplyMapper.selectCount(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode()));
        long claimOverdue = claimApplyMapper.selectCount(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())
                .lt(ClaimApply::getCreatedAt, sla24));
        todos.add(todo("CLAIM_REVIEW", "认领申请待点位审核",
                "审核权在点位。满 24h 系统已自动催办，第 2 次起直接报你；你这边只能再催一次",
                claimPending, claimOverdue, "超过 24 小时", null, null, null, "remind", "CLAIM"));

        // ② 站点已出结论、等我执行积分（唯一必须由系统管理员闭合的一步）
        long execPending = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getStatus, 4));
        long execOverdue = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getStatus, 4)
                .lt(Dispute::getCreatedAt, sla24));
        todos.add(todo("DISPUTE_EXEC", "工单待我处置积分",
                "站点已给结论：执行 / 逐条调整 / 打回重判。事实归站点，你只动分",
                execPending, execOverdue, "超过 24 小时未处置", "disputes", 4, null, "jump", null));

        // ③ 等站点回填现场核验（未处理 + 处理中），超 24h 已催；站点不在岗可电话核实后代填
        long waitPoint = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .in(Dispute::getStatus, 0, 3));
        long waitPointOverdue = disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .in(Dispute::getStatus, 0, 3)
                .lt(Dispute::getCreatedAt, sla24));
        todos.add(todo("DISPUTE_WAIT_POINT", "工单等站点回填核验",
                "超 24h 系统每小时催一次（上限 3 次）；站点不在岗，可电话核实后由你代填",
                waitPoint, waitPointOverdue, "超过 24 小时未回填", "disputes", null, null, "jump", null));

        // ④ 举报待审查：满 24h 系统提醒全体系统管理员，单条上限 3 次
        long reportPending = reportLogMapper.selectCount(new LambdaQueryWrapper<ReportLog>()
                .eq(ReportLog::getStatus, 0));
        long reportOverdue = reportLogMapper.selectCount(new LambdaQueryWrapper<ReportLog>()
                .eq(ReportLog::getStatus, 0)
                .lt(ReportLog::getCreatedAt, sla24));
        todos.add(todo("REPORT", "举报待审查",
                "成立＝物品作废 + 回滚积分，可选择同时禁用发布者；满 24h 系统提醒你",
                reportPending, reportOverdue, "超过 24 小时未处理", "reports", 0, null, "jump", null));

        // ⑤ 丢失件收尾：判丢满 3 天已催点位；找回由点位做，结案/处置积分在这里
        long lostPending = foundItemMapper.selectCount(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.LOST.getCode()));
        long lostOverdue = foundItemMapper.selectCount(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.LOST.getCode())
                .lt(FoundItem::getLostAt, sla3d));
        todos.add(todo("LOST_CLOSE", "丢失件待收尾",
                "找回在点位做；你这边做结案、处置积分、保管督办。满 30 天无未结工单会自动归档",
                lostPending, lostOverdue, "判丢超过 3 天仍无结论", "lost", null, "all", "jump", null));

        // ⑥ 待归还：误领/冒领成立后实物还在认领人手里 —— 已补 14 天催点位 / 30 天自动作废
        long returning = foundItemMapper.selectCount(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.RETURNING.getCode()));
        long returningOverdue = foundItemMapper.selectCount(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getItemStatus, ItemStatus.RETURNING.getCode())
                .lt(FoundItem::getReturningAt, LocalDateTime.now().minusDays(14))
                .isNull(FoundItem::getReturningRemindAt));
        todos.add(todo("RETURNING", "误领件等收回",
                "实物在误领人手里：满 14 天自动催点位一次，满 30 天自动作废并通知三方；你只需盯这张数",
                returning, returningOverdue, "已满 14 天未催到", null, null, null, "none", null));

        // ⑦ 站点保管督办：待站点说明/整改，管理员点「标记已处置」闭环
        long custody = siteLiabilityMapper.selectCount(new LambdaQueryWrapper<SiteLiability>()
                .eq(SiteLiability::getStatus, 0));
        long custodyOverdue = siteLiabilityMapper.selectCount(new LambdaQueryWrapper<SiteLiability>()
                .eq(SiteLiability::getStatus, 0)
                .lt(SiteLiability::getCreatedAt, sla24));
        todos.add(todo("CUSTODY", "站点保管督办待闭环",
                "只记站点考核，不扣学生分；站点说明或赔偿后由你标记已处置",
                custody, custodyOverdue, "超过 24 小时未闭环", "lost", null, "all", "jump", null));

        // ⑧ 监控调取待审批
        long camera = cameraLogMapper.selectCount(new LambdaQueryWrapper<CameraLog>()
                .eq(CameraLog::getStatus, 0));
        long cameraOverdue = cameraLogMapper.selectCount(new LambdaQueryWrapper<CameraLog>()
                .eq(CameraLog::getStatus, 0)
                .lt(CameraLog::getCreatedAt, sla24));
        todos.add(todo("CAMERA", "监控调取待审批",
                "批准 / 拒绝都要写依据；这条只做审计留痕，不影响学生积分",
                camera, cameraOverdue, "超过 24 小时未审批", "camera-logs", 0, null, "jump", null));

        // ⑨ 风控预警：串通 / 认领率异常 / 重复图 / 高频误领 —— 只在真有预警时才出现，
        // 没预警时前端不渲染这张卡，也不再单独占一个页签
        var riskWarnings = riskControlService.getAllWarnings();
        todos.add(todo("RISK_WARNING", "风控预警待核实",
                "看涉及哪些人，直接去用户管理扣分或封号；这条只做提醒，不代替你判断",
                riskWarnings.size(), 0, "",
                "risk", null, null, "jump", null));

        // ⑩ 送到点位待核对：实物已经在站点抽屉里，点位没点「入库核验」。
        //    满 3 天标红（这 3 天是最该催的窗口）；满 30 天会被定时任务自动作废。
        //    核对权在点位，管理员没有代核入口 —— 点这张卡直达点位工作台，代点或电话催。
        List<Long> pendingPlaceIds = foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                        .select(FoundItem::getId)
                        .eq(FoundItem::getItemStatus, ItemStatus.PENDING_PLACEMENT.getCode()))
                .stream().map(FoundItem::getId).toList();
        long intakeWaiting = 0;
        long intakeOverdue = 0;
        if (!pendingPlaceIds.isEmpty()) {
            LocalDateTime threeDaysAgo = LocalDateTime.now().minusDays(3);
            List<HandInLog> delivered = handInLogMapper.selectList(new LambdaQueryWrapper<HandInLog>()
                    .in(HandInLog::getItemId, pendingPlaceIds)
                    .eq(HandInLog::getHandInStatus, 1));
            intakeWaiting = delivered.size();
            intakeOverdue = delivered.stream()
                    .filter(l -> l.getHandedInAt() != null && l.getHandedInAt().isBefore(threeDaysAgo))
                    .count();
        }
        todos.add(todo("INTAKE_CHECK", "送到点位待核对入库",
                "实物已经在站点，点位没点「入库核验」：满 3 天标红，满 30 天会被自动作废 —— 去点位工作台代点，或电话催点位",
                intakeWaiting, intakeOverdue, "超过 3 天未核对", "intake", null, null, "jump", null));

        return todos;
    }

    private TodoItemVO todo(String key, String label, String desc, long count, long overdue,
                            String overdueLabel, String tab, Integer status, String extra,
                            String action, String remindType) {
        TodoItemVO t = new TodoItemVO();
        t.setKey(key);
        t.setLabel(label);
        t.setDesc(desc);
        t.setCount(count);
        t.setOverdue(overdue);
        t.setOverdueLabel(overdueLabel);
        t.setTab(tab);
        t.setStatus(status);
        t.setExtra(extra);
        t.setAction(action);
        t.setRemindType(remindType);
        return t;
    }

    @Override
    public int remindItemClaims(Long itemId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        List<ClaimApply> pending = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode()));
        if (pending.isEmpty()) {
            return 0;
        }
        // 审批权在点位，拾获者已经不参与审核：能定位到站点负责人就发给他；
// 站点没配负责人（或物品还没落到站点）时发给系统管理员——
// 发给拾获者他既处理不了，也会以为流程让他审。
        Long notifyTarget = null;
        if (item.getDropPointId() != null) {
            DropPoint remindPoint = dropPointMapper.selectById(item.getDropPointId());
            if (remindPoint != null && remindPoint.getAdminId() != null) {
                notifyTarget = remindPoint.getAdminId();
            }
        }
        if (notifyTarget == null) {
            notifyTarget = firstSysAdminId();
        }
        if (notifyTarget == null) {
            return 0;
        }
        messageService.push(notifyTarget,
                "有 " + pending.size() + " 条认领申请待点位核对",
                "物品《" + item.getTitle() + "》有人申请认领。请到「点位工作台 · 认领审核」对照答案同意或驳回；"
                        + "到站当面交接、签字后才结算积分。",
                "CLAIM_REMIND", itemId, pending.get(0).getId());
        return 1;
    }

    @Override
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
            // 审批权在点位：按「物品所在站点的负责人」分组提醒；
            // 没配负责人的站点兜底发给系统管理员（不再发给拾获者，他没有审核权）
            Long fallbackAdminId = firstSysAdminId();
            Map<Long, Long> reviewerByItem = new HashMap<>();
            for (Map.Entry<Long, FoundItem> ie : itemById.entrySet()) {
                FoundItem fi = ie.getValue();
                Long target = null;
                if (fi.getDropPointId() != null) {
                    DropPoint p = dropPointMapper.selectById(fi.getDropPointId());
                    if (p != null && p.getAdminId() != null) {
                        target = p.getAdminId();
                    }
                }
                if (target == null) {
                    target = fallbackAdminId;
                }
                reviewerByItem.put(ie.getKey(), target);
            }
            Map<Long, List<ClaimApply>> byReviewer = pending.stream()
                    .filter(a -> reviewerByItem.get(a.getItemId()) != null)
                    .collect(Collectors.groupingBy(a -> reviewerByItem.get(a.getItemId())));

            int sent = 0;
            for (Map.Entry<Long, List<ClaimApply>> e : byReviewer.entrySet()) {
                List<ClaimApply> list = e.getValue();
                List<String> titles = list.stream()
                        .map(a -> "《" + itemById.get(a.getItemId()).getTitle() + "》")
                        .distinct().limit(3).toList();
                String titleText = String.join("、", titles) + (list.stream()
                        .map(a -> a.getItemId()).distinct().count() > 3 ? " 等" : "");
                messageService.push(e.getKey(),
                        "有 " + list.size() + " 条认领申请待点位核对",
                        "物品" + titleText + " 有人申请认领。请到「点位工作台 · 认领审核」对照答案同意或驳回；"
                                + "超时不处理，失主一直拿不到东西。",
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

            // 同一个负责人可能管多个站点，合并成一条，避免一次点提醒收到五六条重复消息
            Map<Long, List<String>> byAdmin = new java.util.LinkedHashMap<>();
            Map<Long, Integer> countByAdmin = new java.util.LinkedHashMap<>();
            Map<Long, Long> firstItemByAdmin = new java.util.LinkedHashMap<>();
            for (Map.Entry<Long, List<Dispute>> e : byPoint.entrySet()) {
                DropPoint point = dropPointMapper.selectById(e.getKey());
                if (point == null || point.getAdminId() == null) {
                    continue;
                }
                List<Dispute> list = e.getValue();
                byAdmin.computeIfAbsent(point.getAdminId(), k -> new java.util.ArrayList<>())
                        .add("站点「" + point.getName() + "」" + list.size() + " 条（"
                                + list.stream().map(d -> "#" + d.getId()).limit(3)
                                .collect(Collectors.joining("、")) + "）");
                countByAdmin.merge(point.getAdminId(), list.size(), Integer::sum);
                firstItemByAdmin.putIfAbsent(point.getAdminId(), list.get(0).getItemId());
            }

            int sent = 0;
            for (Map.Entry<Long, List<String>> e : byAdmin.entrySet()) {
                messageService.push(e.getKey(),
                        "有 " + countByAdmin.get(e.getKey()) + " 条工单等你现场核验",
                        String.join("；", e.getValue())
                        + "。请到「点位工作台 · 纠纷核验」回填现场核验并给出结论。",
                        "DISPUTE_REMIND", firstItemByAdmin.get(e.getKey()), null);
                sent++;
            }
            return sent;
        }

        throw new BusinessException(400, "无法识别的提醒类型");
    }

    @Override
    public List<ExpireWarningVO> getExpireWarnings() {
        LambdaQueryWrapper<FoundItem> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())
                .eq(FoundItem::getExpireWarningSent, 1);

        List<FoundItem> items = foundItemMapper.selectList(wrapper);

        LocalDateTime now = LocalDateTime.now();

        return items.stream()
                .map(item -> {
                    ExpireWarningVO vo = new ExpireWarningVO();
                    vo.setItemId(item.getId());
                    vo.setTitle(item.getTitle());
                    vo.setPublishedAt(item.getPublishedAt());
                    vo.setPerishable(item.getPerishable());

                    User founder = userMapper.selectById(item.getFounderId());
                    vo.setFounderName(founder != null ? founder.getRealName() : null);

                    vo.setDaysSincePublish(
                            ChronoUnit.DAYS.between(item.getPublishedAt(), now));
                    return vo;
                })
                .collect(Collectors.toList());
    }

    @Override
    @Transactional
    public void rollbackCredit(Map<String, Object> request, Long operatorId) {
        Object itemIdObj = request.get("itemId");
        Object applyIdObj = request.get("applyId");
        Object reasonObj = request.get("reason");

        if (itemIdObj == null) {
            throw new BusinessException(400, "物品ID不能为空");
        }
        if (reasonObj == null || reasonObj.toString().isBlank()) {
            throw new BusinessException(400, "回滚原因不能为空");
        }

        Long itemId = Long.valueOf(itemIdObj.toString());
        Long applyId = applyIdObj != null ? Long.valueOf(applyIdObj.toString()) : null;
        String reason = reasonObj.toString();

        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        rollbackUserCredit(publisherId, itemId, applyId, "PICKUP_ISSUE", 3, reason, operatorId);
        rollbackUserCredit(publisherId, itemId, applyId, "CHECK_ISSUE", 1, reason, operatorId);

        if (applyId != null) {
            ClaimApply apply = claimApplyMapper.selectById(applyId);
            if (apply != null) {
                rollbackUserCredit(apply.getClaimerId(), itemId, applyId, "PICKUP_ISSUE", 1, reason, operatorId);
                apply.setCreditRollback(1);
                claimApplyMapper.updateById(apply);
            }
        }

        item.setItemStatus(ItemStatus.VOIDED.getCode());
        foundItemMapper.updateById(item);
    }

    private void rollbackUserCredit(Long userId, Long itemId, Long applyId,
                                    String operationType, int amount,
                                    String reason, Long operatorId) {
        LambdaQueryWrapper<CreditLog> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, operationType)
                .eq(CreditLog::getRelatedItemId, itemId);

        if (creditLogMapper.selectCount(wrapper) == 0) {
            return;
        }

        LambdaQueryWrapper<CreditLog> rollbackWrapper = new LambdaQueryWrapper<>();
        rollbackWrapper.eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, "ROLLBACK")
                .eq(CreditLog::getRelatedItemId, itemId)
                .eq(CreditLog::getChangeAmount, -amount);

        if (creditLogMapper.selectCount(rollbackWrapper) > 0) {
            return;
        }

        creditService.issueCredit(userId, -amount, "ROLLBACK", itemId, applyId, reason, operatorId);
    }

    private User getUserOrThrow(Long userId) {
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw new BusinessException(404, "用户不存在");
        }
        return user;
    }

    /** 站点没配负责人时的兜底接收人：第一个系统管理员 */
    private Long firstSysAdminId() {
        List<User> admins = userMapper.selectList(new LambdaQueryWrapper<User>()
                .eq(User::getRole, UserRole.SYS_ADMIN)
                .eq(User::getStatus, 1)
                .orderByAsc(User::getId)
                .last("LIMIT 1"));
        return admins.isEmpty() ? null : admins.get(0).getId();
    }

    @Override
    @Transactional
    public void adjustCredit(Long userId, Integer newScore, String reason, Long operatorId) {
        if (newScore == null || newScore < 0) {
            throw new BusinessException(400, "积分必须为非负整数");
        }
        User user = getUserOrThrow(userId);
        int oldScore = user.getCreditScore() != null ? user.getCreditScore() : 0;
        int diff = newScore - oldScore;
        if (diff == 0) return;
        // 只通过积分流水做一次增量调整：若先把 credit_score 写成目标值再补一条 diff 流水，
        // 实际分数会变成「目标值 + 差额」，管理员每调一次分都会翻倍
        creditService.issueCredit(userId, diff, "ADMIN_ADJUST", null, null,
                reason != null ? reason : "管理员调整积分", operatorId);
    }

    @Override
    public java.util.List<com.school.lostfound.entity.CreditLog> userCreditLogs(Long userId) {
        LambdaQueryWrapper<com.school.lostfound.entity.CreditLog> w = new LambdaQueryWrapper<>();
        w.eq(com.school.lostfound.entity.CreditLog::getUserId, userId)
         .orderByDesc(com.school.lostfound.entity.CreditLog::getCreatedAt);
        return creditLogMapper.selectList(w);
    }

    private UserVO convertToVO(User user) {
        UserVO vo = new UserVO();
        BeanUtils.copyProperties(user, vo);
        return vo;
    }
}
