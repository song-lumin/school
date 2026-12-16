package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.CreditLog;
import com.school.lostfound.entity.Dispute;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.User;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.enums.UserRole;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.CreditLogMapper;
import com.school.lostfound.mapper.DisputeMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.AdminService;
import com.school.lostfound.service.CreditService;
import com.school.lostfound.service.MessageService;
import com.school.lostfound.vo.DashboardVO;
import com.school.lostfound.vo.ExpireWarningVO;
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
    private final MessageService messageService;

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

        LocalDateTime sevenDaysAgo = LocalDateTime.now().minus(7, ChronoUnit.DAYS);
        List<ClaimApply> recentClaims = claimApplyMapper.selectList(
                new LambdaQueryWrapper<ClaimApply>()
                        .ge(ClaimApply::getCreatedAt, sevenDaysAgo)
                        .eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode()));
        Map<String, Long> claimsByDay = recentClaims.stream()
                .collect(Collectors.groupingBy(
                        c -> c.getCreatedAt().toLocalDate().toString(),
                        Collectors.counting()));
        dashboard.setClaimsByDay(claimsByDay);

        return dashboard;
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
        Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        if (founderId == null) {
            return 0;
        }
        // 审批权在点位：优先提醒物品所在站点的负责人，站点没有负责人时才兜底发给拾获者
        Long notifyTarget = founderId;
        if (item.getDropPointId() != null) {
            DropPoint remindPoint = dropPointMapper.selectById(item.getDropPointId());
            if (remindPoint != null && remindPoint.getAdminId() != null) {
                notifyTarget = remindPoint.getAdminId();
            }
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
            // 审批权在点位：按「物品所在站点的负责人」分组提醒；没配负责人的站点兜底发给拾获者
            Map<Long, Long> reviewerByItem = new HashMap<>();
            for (Map.Entry<Long, FoundItem> ie : itemById.entrySet()) {
                FoundItem fi = ie.getValue();
                Long target = fi.getActualFounderId() != null ? fi.getActualFounderId() : fi.getFounderId();
                if (fi.getDropPointId() != null) {
                    DropPoint p = dropPointMapper.selectById(fi.getDropPointId());
                    if (p != null && p.getAdminId() != null) {
                        target = p.getAdminId();
                    }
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
